"""
Data Integration Hub
Stage 3: Universal data integration infrastructure

This module provides connectors and pipelines for integrating
with external data sources including:
- Accounting systems (QuickBooks, Xero, NetSuite, Sage)
- CRM systems (Salesforce, HubSpot, Dynamics 365)
- Cloud storage (Google Drive, SharePoint, Dropbox)
- Communication (Gmail, Outlook, Slack, Teams)
- Banking (Plaid, Yodlee)
"""
from app.integrations.base import (
    ConnectorBase,
    OAuthConnector,
    APIKeyConnector,
    ConnectorConfig,
    ConnectorStatus,
    SyncResult,
    SyncMode,
    DataDirection,
    RateLimiter,
    RetryPolicy,
    register_connector,
    get_connector_class,
    list_connectors,
)

# Import connectors to trigger registration decorators
# Accounting
from app.integrations.connectors.accounting import quickbooks
from app.integrations.connectors.accounting import xero
from app.integrations.connectors.accounting import netsuite
from app.integrations.connectors.accounting import sage

# Storage
from app.integrations.connectors.storage import google_drive

# Communication
from app.integrations.connectors.communication import gmail
from app.integrations.connectors.communication import outlook
from app.integrations.connectors.communication import slack
from app.integrations.connectors.communication import teams

# CRM
from app.integrations.connectors.crm import salesforce
from app.integrations.connectors.crm import hubspot
from app.integrations.connectors.crm import dynamics365

# Banking
from app.integrations.connectors.banks import plaid

__all__ = [
    # Base classes
    "ConnectorBase",
    "OAuthConnector", 
    "APIKeyConnector",
    
    # Configuration
    "ConnectorConfig",
    "ConnectorStatus",
    "SyncResult",
    "SyncMode",
    "DataDirection",
    
    # Utilities
    "RateLimiter",
    "RetryPolicy",
    
    # Registry
    "register_connector",
    "get_connector_class",
    "list_connectors",
]
