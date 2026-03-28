import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), '..', 'data', 'sap_o2c.db')

CREATE_TABLES_SQL = [
    """CREATE TABLE IF NOT EXISTS sales_order_headers (
        salesOrder TEXT PRIMARY KEY,
        salesOrderType TEXT,
        salesOrganization TEXT,
        distributionChannel TEXT,
        soldToParty TEXT,
        creationDate TEXT,
        totalNetAmount REAL,
        transactionCurrency TEXT,
        overallDeliveryStatus TEXT,
        overallOrdReltdBillgStatus TEXT,
        overallSdDocReferenceStatus TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS sales_order_items (
        salesOrder TEXT,
        salesOrderItem TEXT,
        material TEXT,
        requestedQuantity REAL,
        requestedQuantityUnit TEXT,
        netAmount REAL,
        transactionCurrency TEXT,
        productionPlant TEXT,
        storageLocation TEXT,
        materialGroup TEXT,
        PRIMARY KEY (salesOrder, salesOrderItem)
    )""",
    """CREATE TABLE IF NOT EXISTS sales_order_schedule_lines (
        salesOrder TEXT,
        salesOrderItem TEXT,
        scheduleLine TEXT,
        confirmedDeliveryDate TEXT,
        orderQuantityUnit TEXT,
        confdOrderQtyByMatlAvailCheck REAL,
        PRIMARY KEY (salesOrder, salesOrderItem, scheduleLine)
    )""",
    """CREATE TABLE IF NOT EXISTS billing_document_headers (
        billingDocument TEXT PRIMARY KEY,
        billingDocumentType TEXT,
        creationDate TEXT,
        billingDocumentDate TEXT,
        billingDocumentIsCancelled TEXT,
        cancelledBillingDocument TEXT,
        totalNetAmount REAL,
        transactionCurrency TEXT,
        companyCode TEXT,
        fiscalYear TEXT,
        accountingDocument TEXT,
        soldToParty TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS billing_document_items (
        billingDocument TEXT,
        billingDocumentItem TEXT,
        material TEXT,
        billingQuantity REAL,
        billingQuantityUnit TEXT,
        netAmount REAL,
        transactionCurrency TEXT,
        referenceSdDocument TEXT,
        referenceSdDocumentItem TEXT,
        PRIMARY KEY (billingDocument, billingDocumentItem)
    )""",
    """CREATE TABLE IF NOT EXISTS billing_document_cancellations (
        billingDocument TEXT PRIMARY KEY,
        billingDocumentType TEXT,
        creationDate TEXT,
        billingDocumentIsCancelled TEXT,
        cancelledBillingDocument TEXT,
        totalNetAmount REAL,
        transactionCurrency TEXT,
        companyCode TEXT,
        fiscalYear TEXT,
        accountingDocument TEXT,
        soldToParty TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS outbound_delivery_headers (
        deliveryDocument TEXT PRIMARY KEY,
        creationDate TEXT,
        shippingPoint TEXT,
        actualGoodsMovementDate TEXT,
        overallGoodsMovementStatus TEXT,
        overallPickingStatus TEXT,
        deliveryBlockReason TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS outbound_delivery_items (
        deliveryDocument TEXT,
        deliveryDocumentItem TEXT,
        plant TEXT,
        storageLocation TEXT,
        referenceSdDocument TEXT,
        referenceSdDocumentItem TEXT,
        actualDeliveryQuantity REAL,
        deliveryQuantityUnit TEXT,
        PRIMARY KEY (deliveryDocument, deliveryDocumentItem)
    )""",
    """CREATE TABLE IF NOT EXISTS journal_entry_items (
        companyCode TEXT,
        fiscalYear TEXT,
        accountingDocument TEXT,
        accountingDocumentItem TEXT,
        glAccount TEXT,
        referenceDocument TEXT,
        amountInTransactionCurrency REAL,
        transactionCurrency TEXT,
        amountInCompanyCodeCurrency REAL,
        companyCodeCurrency TEXT,
        postingDate TEXT,
        documentDate TEXT,
        accountingDocumentType TEXT,
        PRIMARY KEY (companyCode, fiscalYear, accountingDocument, accountingDocumentItem)
    )""",
    """CREATE TABLE IF NOT EXISTS payments (
        companyCode TEXT,
        fiscalYear TEXT,
        accountingDocument TEXT,
        accountingDocumentItem TEXT,
        clearingDate TEXT,
        clearingAccountingDocument TEXT,
        clearingDocFiscalYear TEXT,
        amountInTransactionCurrency REAL,
        transactionCurrency TEXT,
        amountInCompanyCodeCurrency REAL,
        companyCodeCurrency TEXT,
        customer TEXT,
        invoiceReference TEXT,
        invoiceReferenceFiscalYear TEXT,
        salesDocument TEXT,
        PRIMARY KEY (companyCode, fiscalYear, accountingDocument, accountingDocumentItem)
    )""",
    """CREATE TABLE IF NOT EXISTS business_partners (
        businessPartner TEXT PRIMARY KEY,
        customer TEXT UNIQUE,
        businessPartnerCategory TEXT,
        businessPartnerFullName TEXT,
        businessPartnerName TEXT,
        industry TEXT,
        creationDate TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS business_partner_addresses (
        businessPartner TEXT,
        addressId TEXT,
        cityName TEXT,
        country TEXT,
        postalCode TEXT,
        region TEXT,
        streetName TEXT,
        PRIMARY KEY (businessPartner, addressId)
    )""",
    """CREATE TABLE IF NOT EXISTS customer_company_assignments (
        customer TEXT,
        companyCode TEXT,
        reconciliationAccount TEXT,
        paymentTerms TEXT,
        PRIMARY KEY (customer, companyCode)
    )""",
    """CREATE TABLE IF NOT EXISTS customer_sales_area_assignments (
        customer TEXT,
        salesOrganization TEXT,
        distributionChannel TEXT,
        division TEXT,
        currency TEXT,
        PRIMARY KEY (customer, salesOrganization, distributionChannel, division)
    )""",
    """CREATE TABLE IF NOT EXISTS products (
        product TEXT PRIMARY KEY,
        productType TEXT,
        productGroup TEXT,
        crossPlantStatus TEXT,
        creationDate TEXT,
        isMarkedForDeletion TEXT,
        grossWeight REAL,
        netWeight REAL,
        weightUnit TEXT,
        baseUnit TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS product_descriptions (
        product TEXT,
        language TEXT,
        productDescription TEXT,
        PRIMARY KEY (product, language)
    )""",
    """CREATE TABLE IF NOT EXISTS product_plants (
        product TEXT,
        plant TEXT,
        storageLocation TEXT,
        PRIMARY KEY (product, plant)
    )""",
    """CREATE TABLE IF NOT EXISTS plants (
        plant TEXT PRIMARY KEY,
        plantName TEXT,
        valuationArea TEXT,
        plantCategory TEXT,
        salesOrganization TEXT,
        distributionChannel TEXT,
        language TEXT
    )""",
]


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    for stmt in CREATE_TABLES_SQL:
        conn.execute(stmt)
    conn.commit()
    conn.close()
