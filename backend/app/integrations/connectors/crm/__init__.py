# CRM connectors
from app.integrations.connectors.crm.salesforce import SalesforceConnector
from app.integrations.connectors.crm.hubspot import HubSpotConnector
from app.integrations.connectors.crm.dynamics365 import Dynamics365Connector

__all__ = [
    "SalesforceConnector",
    "HubSpotConnector",
    "Dynamics365Connector",
]

