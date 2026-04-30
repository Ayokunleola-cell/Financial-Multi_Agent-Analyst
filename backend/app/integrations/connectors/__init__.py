# Connectors package
# Accounting
from app.integrations.connectors.accounting.quickbooks import QuickBooksConnector
from app.integrations.connectors.accounting.xero import XeroConnector
from app.integrations.connectors.accounting.netsuite import NetSuiteConnector
from app.integrations.connectors.accounting.sage import SageConnector

# Storage
from app.integrations.connectors.storage.google_drive import GoogleDriveConnector

# Communication
from app.integrations.connectors.communication.gmail import GmailConnector
from app.integrations.connectors.communication.outlook import OutlookConnector
from app.integrations.connectors.communication.slack import SlackConnector
from app.integrations.connectors.communication.teams import TeamsConnector

# CRM
from app.integrations.connectors.crm.salesforce import SalesforceConnector
from app.integrations.connectors.crm.hubspot import HubSpotConnector
from app.integrations.connectors.crm.dynamics365 import Dynamics365Connector

# Banking
from app.integrations.connectors.banks.plaid import PlaidConnector

__all__ = [
    # Accounting
    "QuickBooksConnector",
    "XeroConnector",
    "NetSuiteConnector",
    "SageConnector",
    # Storage
    "GoogleDriveConnector",
    # Communication
    "GmailConnector",
    "OutlookConnector",
    "SlackConnector",
    "TeamsConnector",
    # CRM
    "SalesforceConnector",
    "HubSpotConnector",
    "Dynamics365Connector",
    # Banking
    "PlaidConnector",
]

