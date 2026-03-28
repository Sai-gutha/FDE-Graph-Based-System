from database import get_connection

NODE_COLORS = {
    'sales_order': '#4A90E2',
    'billing_document': '#E67E22',
    'delivery': '#27AE60',
    'customer': '#9B59B6',
    'product': '#E74C3C',
    'plant': '#1ABC9C',
    'journal_entry': '#F5A623',
    'payment': '#2ECC71',
}

NODE_SHAPES = {
    'sales_order': 'roundrectangle',
    'billing_document': 'hexagon',
    'delivery': 'diamond',
    'customer': 'ellipse',
    'product': 'triangle',
    'plant': 'pentagon',
    'journal_entry': 'octagon',
    'payment': 'star',
}


def build_full_graph():
    conn = get_connection()
    nodes = []
    edges = []
    node_ids = set()

    def add_node(nid, label, ntype, data=None):
        if nid not in node_ids:
            node_ids.add(nid)
            nodes.append({
                'data': {
                    'id': nid,
                    'label': label,
                    'type': ntype,
                    'color': NODE_COLORS.get(ntype, '#95A5A6'),
                    'shape': NODE_SHAPES.get(ntype, 'ellipse'),
                    **(data or {}),
                }
            })

    def add_edge(source, target, label, data=None):
        if source in node_ids and target in node_ids:
            eid = f"{source}__{label}__{target}"
            edges.append({
                'data': {
                    'id': eid,
                    'source': source,
                    'target': target,
                    'label': label,
                    **(data or {}),
                }
            })

    # ── Customers ──────────────────────────────────────────────────────────────
    for row in conn.execute(
        "SELECT businessPartner, customer, businessPartnerFullName, businessPartnerName, industry "
        "FROM business_partners"
    ):
        cid = f"bp_{row['customer'] or row['businessPartner']}"
        name = row['businessPartnerFullName'] or row['businessPartnerName'] or cid
        add_node(cid, name, 'customer', {
            'businessPartner': row['businessPartner'],
            'customer': row['customer'],
            'industry': row['industry'],
        })

    # ── Products ───────────────────────────────────────────────────────────────
    for row in conn.execute(
        "SELECT p.product, p.productType, p.productGroup, pd.productDescription "
        "FROM products p "
        "LEFT JOIN product_descriptions pd ON p.product = pd.product AND pd.language = 'EN'"
    ):
        pid = f"prod_{row['product']}"
        label = row['productDescription'] or f"Product {row['product']}"
        add_node(pid, label[:30], 'product', {
            'product': row['product'],
            'productType': row['productType'],
            'productGroup': row['productGroup'],
        })

    # ── Plants ─────────────────────────────────────────────────────────────────
    for row in conn.execute("SELECT plant, plantName, plantCategory FROM plants"):
        plid = f"plant_{row['plant']}"
        add_node(plid, row['plantName'] or f"Plant {row['plant']}", 'plant', {
            'plant': row['plant'],
            'plantCategory': row['plantCategory'],
        })

    # ── Sales Orders ───────────────────────────────────────────────────────────
    for row in conn.execute(
        "SELECT soh.salesOrder, soh.salesOrderType, soh.soldToParty, soh.creationDate, "
        "soh.totalNetAmount, soh.transactionCurrency, "
        "soh.overallDeliveryStatus, soh.overallOrdReltdBillgStatus, "
        "bp.businessPartnerFullName AS customerName "
        "FROM sales_order_headers soh "
        "LEFT JOIN business_partners bp ON soh.soldToParty = bp.customer"
    ):
        soid = f"so_{row['salesOrder']}"
        add_node(soid, f"SO {row['salesOrder']}", 'sales_order', {
            'salesOrder': row['salesOrder'],
            'salesOrderType': row['salesOrderType'],
            'soldToParty': row['soldToParty'],
            'customerName': row['customerName'],
            'totalNetAmount': row['totalNetAmount'],
            'currency': row['transactionCurrency'],
            'deliveryStatus': row['overallDeliveryStatus'],
            'billingStatus': row['overallOrdReltdBillgStatus'],
            'creationDate': row['creationDate'],
        })
        if row['soldToParty']:
            add_edge(soid, f"bp_{row['soldToParty']}", 'SOLD_TO')

    # Sales Order → Products (via items)
    for row in conn.execute(
        "SELECT DISTINCT salesOrder, material FROM sales_order_items WHERE material IS NOT NULL"
    ):
        add_edge(f"so_{row['salesOrder']}", f"prod_{row['material']}", 'CONTAINS')

    # ── Deliveries ─────────────────────────────────────────────────────────────
    for row in conn.execute(
        "SELECT deliveryDocument, creationDate, shippingPoint, overallGoodsMovementStatus "
        "FROM outbound_delivery_headers"
    ):
        did = f"del_{row['deliveryDocument']}"
        add_node(did, f"DEL {row['deliveryDocument']}", 'delivery', {
            'deliveryDocument': row['deliveryDocument'],
            'creationDate': row['creationDate'],
            'shippingPoint': row['shippingPoint'],
            'goodsMovementStatus': row['overallGoodsMovementStatus'],
        })

    # Delivery ← Sales Order (fulfills)
    for row in conn.execute(
        "SELECT DISTINCT deliveryDocument, referenceSdDocument "
        "FROM outbound_delivery_items WHERE referenceSdDocument IS NOT NULL"
    ):
        add_edge(f"so_{row['referenceSdDocument']}", f"del_{row['deliveryDocument']}", 'FULFILLED_BY')

    # Delivery → Plant
    for row in conn.execute(
        "SELECT DISTINCT deliveryDocument, plant FROM outbound_delivery_items WHERE plant IS NOT NULL"
    ):
        add_edge(f"del_{row['deliveryDocument']}", f"plant_{row['plant']}", 'SHIPS_FROM')

    # ── Billing Documents ──────────────────────────────────────────────────────
    for row in conn.execute(
        "SELECT billingDocument, billingDocumentType, creationDate, totalNetAmount, "
        "transactionCurrency, soldToParty, accountingDocument, billingDocumentIsCancelled "
        "FROM billing_document_headers"
    ):
        bdid = f"bd_{row['billingDocument']}"
        add_node(bdid, f"BD {row['billingDocument']}", 'billing_document', {
            'billingDocument': row['billingDocument'],
            'billingDocumentType': row['billingDocumentType'],
            'totalNetAmount': row['totalNetAmount'],
            'currency': row['transactionCurrency'],
            'soldToParty': row['soldToParty'],
            'accountingDocument': row['accountingDocument'],
            'isCancelled': row['billingDocumentIsCancelled'],
            'creationDate': row['creationDate'],
        })

    # Billing ← Sales Order
    for row in conn.execute(
        "SELECT DISTINCT billingDocument, referenceSdDocument "
        "FROM billing_document_items WHERE referenceSdDocument IS NOT NULL"
    ):
        add_edge(f"so_{row['referenceSdDocument']}", f"bd_{row['billingDocument']}", 'BILLED_AS')

    # ── Journal Entries ────────────────────────────────────────────────────────
    for row in conn.execute(
        "SELECT accountingDocument, companyCode, fiscalYear, "
        "SUM(amountInTransactionCurrency) AS totalAmount, transactionCurrency, postingDate "
        "FROM journal_entry_items "
        "GROUP BY accountingDocument, companyCode, fiscalYear"
    ):
        jeid = f"je_{row['companyCode']}_{row['fiscalYear']}_{row['accountingDocument']}"
        add_node(jeid, f"JE {row['accountingDocument']}", 'journal_entry', {
            'accountingDocument': row['accountingDocument'],
            'companyCode': row['companyCode'],
            'fiscalYear': row['fiscalYear'],
            'totalAmount': row['totalAmount'],
            'currency': row['transactionCurrency'],
            'postingDate': row['postingDate'],
        })

    # Billing → Journal Entry
    for row in conn.execute(
        "SELECT billingDocument, accountingDocument, companyCode, fiscalYear "
        "FROM billing_document_headers WHERE accountingDocument IS NOT NULL"
    ):
        bdid = f"bd_{row['billingDocument']}"
        jeid = f"je_{row['companyCode']}_{row['fiscalYear']}_{row['accountingDocument']}"
        add_edge(bdid, jeid, 'POSTED_AS')

    # ── Payments ───────────────────────────────────────────────────────────────
    for row in conn.execute(
        "SELECT invoiceReference, companyCode, fiscalYear, accountingDocument, "
        "SUM(amountInTransactionCurrency) AS totalAmount, transactionCurrency, "
        "clearingDate, customer "
        "FROM payments "
        "GROUP BY invoiceReference, companyCode, fiscalYear, accountingDocument"
    ):
        payid = f"pay_{row['companyCode']}_{row['fiscalYear']}_{row['accountingDocument']}"
        add_node(payid, f"PAY {row['accountingDocument']}", 'payment', {
            'accountingDocument': row['accountingDocument'],
            'companyCode': row['companyCode'],
            'fiscalYear': row['fiscalYear'],
            'invoiceReference': row['invoiceReference'],
            'totalAmount': row['totalAmount'],
            'currency': row['transactionCurrency'],
            'clearingDate': row['clearingDate'],
            'customer': row['customer'],
        })
        if row['invoiceReference']:
            add_edge(f"bd_{row['invoiceReference']}", payid, 'CLEARED_BY')

    conn.close()

    type_counts = {}
    for n in nodes:
        t = n['data']['type']
        type_counts[t] = type_counts.get(t, 0) + 1

    return {
        'nodes': nodes,
        'edges': edges,
        'stats': {
            'total_nodes': len(nodes),
            'total_edges': len(edges),
            'node_types': type_counts,
        },
    }


def get_node_subgraph(node_id: str):
    full = build_full_graph()
    connected = {node_id}
    rel_edges = []

    for e in full['edges']:
        s, t = e['data']['source'], e['data']['target']
        if s == node_id or t == node_id:
            rel_edges.append(e)
            connected.add(s)
            connected.add(t)

    return {
        'nodes': [n for n in full['nodes'] if n['data']['id'] in connected],
        'edges': rel_edges,
    }


def get_sales_order_flow(sales_order_id: str):
    full = build_full_graph()
    start = f"so_{sales_order_id}"

    # Build adjacency map
    adj: dict[str, set] = {}
    for e in full['edges']:
        s, t = e['data']['source'], e['data']['target']
        adj.setdefault(s, set()).add(t)
        adj.setdefault(t, set()).add(s)

    # BFS from starting node
    visited: set[str] = set()
    queue = [start]
    while queue:
        cur = queue.pop(0)
        if cur in visited:
            continue
        visited.add(cur)
        for nb in adj.get(cur, []):
            if nb not in visited:
                queue.append(nb)

    rel_nodes = [n for n in full['nodes'] if n['data']['id'] in visited]
    rel_edges = [e for e in full['edges']
                 if e['data']['source'] in visited and e['data']['target'] in visited]

    return {'nodes': rel_nodes, 'edges': rel_edges}
