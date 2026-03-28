import json
import glob
import os
from database import get_connection, init_db

DATA_ROOT = os.path.join(os.path.dirname(__file__), '..', 'data', 'sap-o2c-data')


def load_jsonl(table_dir):
    records = []
    files = glob.glob(os.path.join(DATA_ROOT, table_dir, '*.jsonl'))
    for f in sorted(files):
        with open(f, encoding='utf-8') as fp:
            for line in fp:
                line = line.strip()
                if line:
                    records.append(json.loads(line))
    return records


def ingest_all():
    print("Initializing database schema...")
    init_db()
    conn = get_connection()

    # Sales Order Headers
    records = load_jsonl('sales_order_headers')
    conn.executemany(
        "INSERT OR REPLACE INTO sales_order_headers VALUES (?,?,?,?,?,?,?,?,?,?,?)",
        [(r.get('salesOrder'), r.get('salesOrderType'), r.get('salesOrganization'),
          r.get('distributionChannel'), r.get('soldToParty'), r.get('creationDate'),
          r.get('totalNetAmount'), r.get('transactionCurrency'),
          r.get('overallDeliveryStatus'), r.get('overallOrdReltdBillgStatus'),
          r.get('overallSdDocReferenceStatus')) for r in records]
    )
    print(f"  sales_order_headers: {len(records)}")

    # Sales Order Items
    records = load_jsonl('sales_order_items')
    conn.executemany(
        "INSERT OR REPLACE INTO sales_order_items VALUES (?,?,?,?,?,?,?,?,?,?)",
        [(r.get('salesOrder'), r.get('salesOrderItem'), r.get('material'),
          r.get('requestedQuantity'), r.get('requestedQuantityUnit'),
          r.get('netAmount'), r.get('transactionCurrency'),
          r.get('productionPlant'), r.get('storageLocation'), r.get('materialGroup')) for r in records]
    )
    print(f"  sales_order_items: {len(records)}")

    # Sales Order Schedule Lines
    records = load_jsonl('sales_order_schedule_lines')
    conn.executemany(
        "INSERT OR REPLACE INTO sales_order_schedule_lines VALUES (?,?,?,?,?,?)",
        [(r.get('salesOrder'), r.get('salesOrderItem'), r.get('scheduleLine'),
          r.get('confirmedDeliveryDate'), r.get('orderQuantityUnit'),
          r.get('confdOrderQtyByMatlAvailCheck')) for r in records]
    )
    print(f"  sales_order_schedule_lines: {len(records)}")

    # Billing Document Headers
    records = load_jsonl('billing_document_headers')
    conn.executemany(
        "INSERT OR REPLACE INTO billing_document_headers VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
        [(r.get('billingDocument'), r.get('billingDocumentType'), r.get('creationDate'),
          r.get('billingDocumentDate'), r.get('billingDocumentIsCancelled'),
          r.get('cancelledBillingDocument'), r.get('totalNetAmount'),
          r.get('transactionCurrency'), r.get('companyCode'), r.get('fiscalYear'),
          r.get('accountingDocument'), r.get('soldToParty')) for r in records]
    )
    print(f"  billing_document_headers: {len(records)}")

    # Billing Document Items
    records = load_jsonl('billing_document_items')
    conn.executemany(
        "INSERT OR REPLACE INTO billing_document_items VALUES (?,?,?,?,?,?,?,?,?)",
        [(r.get('billingDocument'), r.get('billingDocumentItem'), r.get('material'),
          r.get('billingQuantity'), r.get('billingQuantityUnit'), r.get('netAmount'),
          r.get('transactionCurrency'), r.get('referenceSdDocument'),
          r.get('referenceSdDocumentItem')) for r in records]
    )
    print(f"  billing_document_items: {len(records)}")

    # Billing Document Cancellations
    records = load_jsonl('billing_document_cancellations')
    conn.executemany(
        "INSERT OR REPLACE INTO billing_document_cancellations VALUES (?,?,?,?,?,?,?,?,?,?,?)",
        [(r.get('billingDocument'), r.get('billingDocumentType'), r.get('creationDate'),
          r.get('billingDocumentIsCancelled'), r.get('cancelledBillingDocument'),
          r.get('totalNetAmount'), r.get('transactionCurrency'), r.get('companyCode'),
          r.get('fiscalYear'), r.get('accountingDocument'), r.get('soldToParty')) for r in records]
    )
    print(f"  billing_document_cancellations: {len(records)}")

    # Outbound Delivery Headers
    records = load_jsonl('outbound_delivery_headers')
    conn.executemany(
        "INSERT OR REPLACE INTO outbound_delivery_headers VALUES (?,?,?,?,?,?,?)",
        [(r.get('deliveryDocument'), r.get('creationDate'), r.get('shippingPoint'),
          r.get('actualGoodsMovementDate'), r.get('overallGoodsMovementStatus'),
          r.get('overallPickingStatus'), r.get('deliveryBlockReason')) for r in records]
    )
    print(f"  outbound_delivery_headers: {len(records)}")

    # Outbound Delivery Items
    records = load_jsonl('outbound_delivery_items')
    conn.executemany(
        "INSERT OR REPLACE INTO outbound_delivery_items VALUES (?,?,?,?,?,?,?,?)",
        [(r.get('deliveryDocument'), r.get('deliveryDocumentItem'), r.get('plant'),
          r.get('storageLocation'), r.get('referenceSdDocument'),
          r.get('referenceSdDocumentItem'), r.get('actualDeliveryQuantity'),
          r.get('deliveryQuantityUnit')) for r in records]
    )
    print(f"  outbound_delivery_items: {len(records)}")

    # Journal Entry Items
    records = load_jsonl('journal_entry_items_accounts_receivable')
    conn.executemany(
        "INSERT OR REPLACE INTO journal_entry_items VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
        [(r.get('companyCode'), r.get('fiscalYear'), r.get('accountingDocument'),
          r.get('accountingDocumentItem'), r.get('glAccount'), r.get('referenceDocument'),
          r.get('amountInTransactionCurrency'), r.get('transactionCurrency'),
          r.get('amountInCompanyCodeCurrency'), r.get('companyCodeCurrency'),
          r.get('postingDate'), r.get('documentDate'), r.get('accountingDocumentType')) for r in records]
    )
    print(f"  journal_entry_items: {len(records)}")

    # Payments
    records = load_jsonl('payments_accounts_receivable')
    conn.executemany(
        "INSERT OR REPLACE INTO payments VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        [(r.get('companyCode'), r.get('fiscalYear'), r.get('accountingDocument'),
          r.get('accountingDocumentItem'), r.get('clearingDate'),
          r.get('clearingAccountingDocument'), r.get('clearingDocFiscalYear'),
          r.get('amountInTransactionCurrency'), r.get('transactionCurrency'),
          r.get('amountInCompanyCodeCurrency'), r.get('companyCodeCurrency'),
          r.get('customer'), r.get('invoiceReference'), r.get('invoiceReferenceFiscalYear'),
          r.get('salesDocument')) for r in records]
    )
    print(f"  payments: {len(records)}")

    # Business Partners
    records = load_jsonl('business_partners')
    conn.executemany(
        "INSERT OR REPLACE INTO business_partners VALUES (?,?,?,?,?,?,?)",
        [(r.get('businessPartner'), r.get('customer'), r.get('businessPartnerCategory'),
          r.get('businessPartnerFullName'), r.get('businessPartnerName'),
          r.get('industry'), r.get('creationDate')) for r in records]
    )
    print(f"  business_partners: {len(records)}")

    # Business Partner Addresses
    records = load_jsonl('business_partner_addresses')
    conn.executemany(
        "INSERT OR REPLACE INTO business_partner_addresses VALUES (?,?,?,?,?,?,?)",
        [(r.get('businessPartner'), r.get('addressId'), r.get('cityName'),
          r.get('country'), r.get('postalCode'), r.get('region'),
          r.get('streetName')) for r in records]
    )
    print(f"  business_partner_addresses: {len(records)}")

    # Customer Company Assignments
    records = load_jsonl('customer_company_assignments')
    conn.executemany(
        "INSERT OR REPLACE INTO customer_company_assignments VALUES (?,?,?,?)",
        [(r.get('customer'), r.get('companyCode'), r.get('reconciliationAccount'),
          r.get('paymentTerms')) for r in records]
    )
    print(f"  customer_company_assignments: {len(records)}")

    # Customer Sales Area Assignments
    records = load_jsonl('customer_sales_area_assignments')
    conn.executemany(
        "INSERT OR REPLACE INTO customer_sales_area_assignments VALUES (?,?,?,?,?)",
        [(r.get('customer'), r.get('salesOrganization'), r.get('distributionChannel'),
          r.get('division'), r.get('currency')) for r in records]
    )
    print(f"  customer_sales_area_assignments: {len(records)}")

    # Products
    records = load_jsonl('products')
    conn.executemany(
        "INSERT OR REPLACE INTO products VALUES (?,?,?,?,?,?,?,?,?,?)",
        [(r.get('product'), r.get('productType'), r.get('productGroup'),
          r.get('crossPlantStatus'), r.get('creationDate'), r.get('isMarkedForDeletion'),
          r.get('grossWeight'), r.get('netWeight'), r.get('weightUnit'),
          r.get('baseUnit')) for r in records]
    )
    print(f"  products: {len(records)}")

    # Product Descriptions
    records = load_jsonl('product_descriptions')
    conn.executemany(
        "INSERT OR REPLACE INTO product_descriptions VALUES (?,?,?)",
        [(r.get('product'), r.get('language'), r.get('productDescription')) for r in records]
    )
    print(f"  product_descriptions: {len(records)}")

    # Product Plants (store product-plant assignments)
    records = load_jsonl('product_plants')
    conn.executemany(
        "INSERT OR REPLACE INTO product_plants VALUES (?,?,?)",
        [(r.get('product'), r.get('plant'), r.get('storageLocation')) for r in records]
    )
    print(f"  product_plants: {len(records)}")

    # Plants
    records = load_jsonl('plants')
    conn.executemany(
        "INSERT OR REPLACE INTO plants VALUES (?,?,?,?,?,?,?)",
        [(r.get('plant'), r.get('plantName'), r.get('valuationArea'),
          r.get('plantCategory'), r.get('salesOrganization'),
          r.get('distributionChannel'), r.get('language')) for r in records]
    )
    print(f"  plants: {len(records)}")

    conn.commit()
    conn.close()
    print("\nData ingestion complete!")


if __name__ == '__main__':
    ingest_all()
