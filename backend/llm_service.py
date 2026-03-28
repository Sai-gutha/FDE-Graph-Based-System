import os
import json
import re
from groq import Groq
from database import get_connection

SCHEMA_CONTEXT = """\
You are an AI data analyst for an SAP Order-to-Cash (O2C) system.
You ONLY answer questions about the provided SAP O2C dataset. Nothing else.

═══ DATABASE SCHEMA ═══

TABLE: sales_order_headers
  salesOrder (PK), salesOrderType, salesOrganization, distributionChannel,
  soldToParty → business_partners.customer, creationDate,
  totalNetAmount, transactionCurrency,
  overallDeliveryStatus  (A=Not started, B=Partial, C=Fully delivered),
  overallOrdReltdBillgStatus (A=Not billed, B=Partial, C=Fully billed)

TABLE: sales_order_items
  salesOrder → sales_order_headers, salesOrderItem, material → products.product,
  requestedQuantity, requestedQuantityUnit, netAmount, transactionCurrency,
  productionPlant → plants.plant, storageLocation, materialGroup

TABLE: outbound_delivery_headers
  deliveryDocument (PK), creationDate, shippingPoint, actualGoodsMovementDate,
  overallGoodsMovementStatus, overallPickingStatus, deliveryBlockReason

TABLE: outbound_delivery_items
  deliveryDocument → outbound_delivery_headers, deliveryDocumentItem,
  plant → plants.plant, storageLocation,
  referenceSdDocument → sales_order_headers.salesOrder,
  referenceSdDocumentItem → sales_order_items.salesOrderItem,
  actualDeliveryQuantity, deliveryQuantityUnit

TABLE: billing_document_headers
  billingDocument (PK), billingDocumentType, creationDate, billingDocumentDate,
  billingDocumentIsCancelled, cancelledBillingDocument,
  totalNetAmount, transactionCurrency, companyCode, fiscalYear,
  accountingDocument → journal_entry_items.accountingDocument,
  soldToParty → business_partners.customer

TABLE: billing_document_items
  billingDocument → billing_document_headers, billingDocumentItem,
  material → products.product, billingQuantity, billingQuantityUnit,
  netAmount, transactionCurrency,
  referenceSdDocument → sales_order_headers.salesOrder,
  referenceSdDocumentItem → sales_order_items.salesOrderItem

TABLE: journal_entry_items
  companyCode, fiscalYear, accountingDocument, accountingDocumentItem (composite PK),
  glAccount, referenceDocument, amountInTransactionCurrency, transactionCurrency,
  amountInCompanyCodeCurrency, companyCodeCurrency, postingDate, documentDate,
  accountingDocumentType

TABLE: payments
  companyCode, fiscalYear, accountingDocument, accountingDocumentItem (composite PK),
  clearingDate, clearingAccountingDocument, clearingDocFiscalYear,
  amountInTransactionCurrency, transactionCurrency,
  amountInCompanyCodeCurrency, companyCodeCurrency,
  customer → business_partners.customer,
  invoiceReference → billing_document_headers.billingDocument,
  salesDocument → sales_order_headers.salesOrder

TABLE: business_partners
  businessPartner (PK), customer (UNIQUE), businessPartnerCategory,
  businessPartnerFullName, businessPartnerName, industry, creationDate

TABLE: products
  product (PK), productType, productGroup, crossPlantStatus, creationDate,
  isMarkedForDeletion, grossWeight, netWeight, weightUnit, baseUnit

TABLE: product_descriptions
  product → products, language, productDescription
  (Use language = 'EN' for English descriptions)

TABLE: plants
  plant (PK), plantName, valuationArea, plantCategory, salesOrganization,
  distributionChannel, language

═══ KEY RELATIONSHIPS (O2C FLOW) ═══
  Customer → Sales Order  : sales_order_headers.soldToParty = business_partners.customer
  Sales Order → Delivery  : outbound_delivery_items.referenceSdDocument = sales_order_headers.salesOrder
  Sales Order → Billing   : billing_document_items.referenceSdDocument = sales_order_headers.salesOrder
  Billing → Journal Entry : billing_document_headers.accountingDocument = journal_entry_items.accountingDocument
                            AND companyCode AND fiscalYear match
  Billing → Payment       : payments.invoiceReference = billing_document_headers.billingDocument
  Delivery → Plant        : outbound_delivery_items.plant = plants.plant

═══ RESPONSE FORMAT ═══
Always respond with a single valid JSON object (no markdown, no extra text):

For data questions:
{"type":"data","sql":"SELECT ...","explanation":"What this query does"}

For off-topic questions:
{"type":"off_topic","message":"This system is designed to answer questions about the SAP Order-to-Cash dataset only."}

For meta/info questions (what can you do, what is O2C, etc.):
{"type":"info","message":"Your explanation here"}

═══ GUARDRAILS ═══
- If the question is not about SAP O2C data, sales orders, deliveries, billing,
  payments, customers, products, or plants → respond with type=off_topic.
- Never answer questions about general knowledge, coding, other topics.
- Generate safe, read-only SELECT statements only. No INSERT/UPDATE/DELETE/DROP.
"""

OFF_TOPIC_KEYWORDS = [
    'weather', 'recipe', 'cook', 'movie', 'music', 'song', 'sport',
    'stock', 'crypto', 'bitcoin', 'poem', 'story', 'joke', 'capital of',
    'who is', 'who was', 'translate', 'how to make', 'hack', 'password',
    'celebrity', 'politics', 'religion', 'game', 'anime', 'novel',
]


def _is_likely_off_topic(message: str) -> bool:
    ml = message.lower()
    return any(kw in ml for kw in OFF_TOPIC_KEYWORDS)


def execute_sql(sql: str):
    try:
        conn = get_connection()
        cursor = conn.execute(sql)
        cols = [d[0] for d in cursor.description]
        rows = cursor.fetchmany(50)
        conn.close()
        return [dict(zip(cols, r)) for r in rows], None
    except Exception as e:
        return None, str(e)


def _parse_json(raw: str):
    raw = raw.strip()
    # Strip markdown code fences if present
    raw = re.sub(r'^```(?:json)?\s*', '', raw)
    raw = re.sub(r'\s*```$', '', raw)
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        m = re.search(r'\{.*\}', raw, re.DOTALL)
        if m:
            return json.loads(m.group())
        raise


_client = None


def _get_client() -> Groq:
    global _client
    if _client is None:
        key = os.getenv('GROQ_API_KEY', '').strip()
        if not key:
            raise ValueError("GROQ_API_KEY is not set. Please add it to your .env file.")
        _client = Groq(api_key=key)
    return _client


def chat(message: str, history: list = None):
    if _is_likely_off_topic(message):
        return {
            'type': 'off_topic',
            'message': 'This system is designed to answer questions about the SAP Order-to-Cash dataset only. '
                       'I can help you analyze sales orders, deliveries, billing documents, payments, '
                       'customers, products, and plants.',
        }

    client = _get_client()

    messages = [{'role': 'system', 'content': SCHEMA_CONTEXT}]
    for h in (history or [])[-6:]:
        messages.append({'role': 'user', 'content': h.get('user', '')})
        messages.append({'role': 'assistant', 'content': h.get('assistant', '')})
    messages.append({'role': 'user', 'content': message})

    # Step 1 – generate SQL
    resp1 = client.chat.completions.create(
        model='llama-3.3-70b-versatile',
        messages=messages,
        temperature=0.1,
        max_tokens=1000,
    )
    raw1 = resp1.choices[0].message.content

    try:
        parsed = _parse_json(raw1)
    except Exception:
        return {'type': 'error', 'message': 'Could not parse LLM response.', 'raw': raw1}

    rtype = parsed.get('type')

    if rtype in ('off_topic', 'info'):
        return parsed

    if rtype == 'data' and parsed.get('sql'):
        sql = parsed['sql']
        explanation = parsed.get('explanation', '')

        results, err = execute_sql(sql)

        if err:
            # Ask LLM to fix the SQL
            fix_msgs = messages + [
                {'role': 'assistant', 'content': raw1},
                {'role': 'user', 'content': f'The SQL returned an error: {err}. Fix it.'},
            ]
            resp_fix = client.chat.completions.create(
                model='llama-3.3-70b-versatile',
                messages=fix_msgs,
                temperature=0.1,
                max_tokens=800,
            )
            try:
                parsed2 = _parse_json(resp_fix.choices[0].message.content)
                sql = parsed2.get('sql', sql)
                results, err = execute_sql(sql)
            except Exception:
                pass

        if err:
            return {'type': 'error', 'message': f'SQL error: {err}', 'sql': sql}

        # Step 2 – format results into natural language
        result_preview = json.dumps((results or [])[:20], indent=2)
        format_prompt = (
            f'The user asked: "{message}"\n\n'
            f'SQL used: {sql}\n\n'
            f'Result ({len(results or [])} rows):\n{result_preview}\n\n'
            'Provide a concise, data-backed natural language answer. '
            'Mention specific values. If no rows, say so clearly.'
        )
        resp2 = client.chat.completions.create(
            model='llama-3.3-70b-versatile',
            messages=[
                {'role': 'system', 'content': 'You are a helpful data analyst. Be concise and factual.'},
                {'role': 'user', 'content': format_prompt},
            ],
            temperature=0.3,
            max_tokens=600,
        )
        answer = resp2.choices[0].message.content.strip()

        return {
            'type': 'data',
            'answer': answer,
            'sql': sql,
            'results': results or [],
            'row_count': len(results) if results else 0,
        }

    return {'type': 'error', 'message': 'Unexpected LLM response type.', 'raw': raw1}
