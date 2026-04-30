"""
Internationalization (i18n) System
Multi-language, multi-currency, and regional compliance support.
"""
from typing import Dict, Any, Optional, List, Callable
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from decimal import Decimal
import structlog

logger = structlog.get_logger()


class SupportedLanguage(str, Enum):
    """Supported languages."""
    EN = "en"  # English
    ES = "es"  # Spanish
    FR = "fr"  # French
    DE = "de"  # German
    PT = "pt"  # Portuguese
    IT = "it"  # Italian
    NL = "nl"  # Dutch
    JA = "ja"  # Japanese
    ZH = "zh"  # Chinese
    KO = "ko"  # Korean


class SupportedCurrency(str, Enum):
    """Supported currencies."""
    USD = "USD"
    EUR = "EUR"
    GBP = "GBP"
    JPY = "JPY"
    CNY = "CNY"
    CAD = "CAD"
    AUD = "AUD"
    CHF = "CHF"
    BRL = "BRL"
    INR = "INR"
    MXN = "MXN"
    SGD = "SGD"
    HKD = "HKD"


class ComplianceRegion(str, Enum):
    """Compliance regions."""
    US = "us"
    EU = "eu"
    UK = "uk"
    APAC = "apac"
    LATAM = "latam"
    CANADA = "canada"
    GLOBAL = "global"


@dataclass
class CurrencyFormat:
    """Currency formatting configuration."""
    code: SupportedCurrency
    symbol: str
    name: str
    decimal_places: int = 2
    thousands_separator: str = ","
    decimal_separator: str = "."
    symbol_before: bool = True
    
    def format(self, amount: float) -> str:
        """Format an amount in this currency."""
        formatted = f"{abs(amount):,.{self.decimal_places}f}"
        formatted = formatted.replace(",", "~").replace(".", self.decimal_separator).replace("~", self.thousands_separator)
        
        if amount < 0:
            formatted = f"-{formatted}"
        
        if self.symbol_before:
            return f"{self.symbol}{formatted}"
        else:
            return f"{formatted} {self.symbol}"


@dataclass
class DateFormat:
    """Date formatting configuration."""
    date_format: str  # %Y-%m-%d, %d/%m/%Y, etc.
    time_format: str  # %H:%M, %I:%M %p
    datetime_format: str
    first_day_of_week: int = 0  # 0=Sunday, 1=Monday
    
    def format_date(self, dt: datetime) -> str:
        return dt.strftime(self.date_format)
    
    def format_time(self, dt: datetime) -> str:
        return dt.strftime(self.time_format)
    
    def format_datetime(self, dt: datetime) -> str:
        return dt.strftime(self.datetime_format)


@dataclass
class LocaleConfig:
    """Locale configuration."""
    language: SupportedLanguage
    region: str  # ISO country code
    currency: CurrencyFormat
    date_format: DateFormat
    timezone: str
    
    # Number formatting
    number_decimal_separator: str = "."
    number_thousands_separator: str = ","
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "language": self.language.value,
            "region": self.region,
            "currency": self.currency.code.value,
            "timezone": self.timezone,
        }


@dataclass
class ComplianceRequirement:
    """A compliance requirement for a region."""
    id: str
    name: str
    description: str
    region: ComplianceRegion
    category: str  # data_privacy, financial, tax, etc.
    is_mandatory: bool = True
    effective_date: Optional[datetime] = None
    
    # Implementation
    validation_rules: List[str] = field(default_factory=list)
    data_retention_days: Optional[int] = None
    consent_required: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "region": self.region.value,
            "category": self.category,
            "is_mandatory": self.is_mandatory,
        }


# Currency configurations
CURRENCY_FORMATS: Dict[str, CurrencyFormat] = {
    "USD": CurrencyFormat(SupportedCurrency.USD, "$", "US Dollar"),
    "EUR": CurrencyFormat(SupportedCurrency.EUR, "€", "Euro", symbol_before=False),
    "GBP": CurrencyFormat(SupportedCurrency.GBP, "£", "British Pound"),
    "JPY": CurrencyFormat(SupportedCurrency.JPY, "¥", "Japanese Yen", decimal_places=0),
    "CNY": CurrencyFormat(SupportedCurrency.CNY, "¥", "Chinese Yuan"),
    "CAD": CurrencyFormat(SupportedCurrency.CAD, "CA$", "Canadian Dollar"),
    "AUD": CurrencyFormat(SupportedCurrency.AUD, "A$", "Australian Dollar"),
    "CHF": CurrencyFormat(SupportedCurrency.CHF, "CHF ", "Swiss Franc"),
    "BRL": CurrencyFormat(SupportedCurrency.BRL, "R$", "Brazilian Real", 
                          thousands_separator=".", decimal_separator=","),
    "INR": CurrencyFormat(SupportedCurrency.INR, "₹", "Indian Rupee"),
    "MXN": CurrencyFormat(SupportedCurrency.MXN, "MX$", "Mexican Peso"),
    "SGD": CurrencyFormat(SupportedCurrency.SGD, "S$", "Singapore Dollar"),
    "HKD": CurrencyFormat(SupportedCurrency.HKD, "HK$", "Hong Kong Dollar"),
}

# Date formats by region
DATE_FORMATS: Dict[str, DateFormat] = {
    "us": DateFormat(
        date_format="%m/%d/%Y",
        time_format="%I:%M %p",
        datetime_format="%m/%d/%Y %I:%M %p",
        first_day_of_week=0,
    ),
    "eu": DateFormat(
        date_format="%d/%m/%Y",
        time_format="%H:%M",
        datetime_format="%d/%m/%Y %H:%M",
        first_day_of_week=1,
    ),
    "uk": DateFormat(
        date_format="%d/%m/%Y",
        time_format="%H:%M",
        datetime_format="%d/%m/%Y %H:%M",
        first_day_of_week=1,
    ),
    "jp": DateFormat(
        date_format="%Y年%m月%d日",
        time_format="%H:%M",
        datetime_format="%Y年%m月%d日 %H:%M",
        first_day_of_week=0,
    ),
    "cn": DateFormat(
        date_format="%Y年%m月%d日",
        time_format="%H:%M",
        datetime_format="%Y年%m月%d日 %H:%M",
        first_day_of_week=1,
    ),
    "iso": DateFormat(
        date_format="%Y-%m-%d",
        time_format="%H:%M:%S",
        datetime_format="%Y-%m-%dT%H:%M:%S",
        first_day_of_week=1,
    ),
}


class TranslationManager:
    """
    Translation management system.
    
    Provides:
    - Translation loading
    - Fallback handling
    - Interpolation
    """
    
    def __init__(self):
        self._translations: Dict[str, Dict[str, str]] = {}
        self._fallback_language = SupportedLanguage.EN
        self.logger = structlog.get_logger()
        
        # Load built-in translations
        self._load_builtin_translations()
    
    def _load_builtin_translations(self):
        """Load built-in translations."""
        self._translations = {
            "en": {
                # Common
                "common.save": "Save",
                "common.cancel": "Cancel",
                "common.delete": "Delete",
                "common.edit": "Edit",
                "common.create": "Create",
                "common.search": "Search",
                "common.loading": "Loading...",
                "common.error": "Error",
                "common.success": "Success",
                "common.confirm": "Confirm",
                "common.yes": "Yes",
                "common.no": "No",
                
                # Navigation
                "nav.dashboard": "Dashboard",
                "nav.agents": "Agents",
                "nav.documents": "Documents",
                "nav.analytics": "Analytics",
                "nav.settings": "Settings",
                "nav.marketplace": "Marketplace",
                
                # Dashboard
                "dashboard.welcome": "Welcome back, {name}!",
                "dashboard.overview": "Overview",
                "dashboard.recent_activity": "Recent Activity",
                "dashboard.quick_actions": "Quick Actions",
                
                # Agents
                "agents.title": "AI Agents",
                "agents.create_new": "Create New Agent",
                "agents.running": "Running",
                "agents.stopped": "Stopped",
                "agents.success_rate": "Success Rate",
                
                # Documents
                "documents.upload": "Upload Document",
                "documents.processing": "Processing",
                "documents.completed": "Completed",
                "documents.failed": "Failed",
                
                # Analytics
                "analytics.insights": "AI Insights",
                "analytics.reports": "Reports",
                "analytics.dashboards": "Dashboards",
                "analytics.export": "Export",
                
                # Errors
                "error.generic": "Something went wrong. Please try again.",
                "error.not_found": "Resource not found",
                "error.unauthorized": "You are not authorized to perform this action",
                "error.validation": "Please check your input and try again",
            },
            "es": {
                # Common
                "common.save": "Guardar",
                "common.cancel": "Cancelar",
                "common.delete": "Eliminar",
                "common.edit": "Editar",
                "common.create": "Crear",
                "common.search": "Buscar",
                "common.loading": "Cargando...",
                "common.error": "Error",
                "common.success": "Éxito",
                "common.confirm": "Confirmar",
                "common.yes": "Sí",
                "common.no": "No",
                
                # Navigation
                "nav.dashboard": "Panel de Control",
                "nav.agents": "Agentes",
                "nav.documents": "Documentos",
                "nav.analytics": "Análisis",
                "nav.settings": "Configuración",
                "nav.marketplace": "Tienda",
                
                # Dashboard
                "dashboard.welcome": "¡Bienvenido de nuevo, {name}!",
                "dashboard.overview": "Resumen",
                "dashboard.recent_activity": "Actividad Reciente",
                "dashboard.quick_actions": "Acciones Rápidas",
                
                # Agents
                "agents.title": "Agentes IA",
                "agents.create_new": "Crear Nuevo Agente",
                "agents.running": "Ejecutando",
                "agents.stopped": "Detenido",
                "agents.success_rate": "Tasa de Éxito",
            },
            "fr": {
                # Common
                "common.save": "Enregistrer",
                "common.cancel": "Annuler",
                "common.delete": "Supprimer",
                "common.edit": "Modifier",
                "common.create": "Créer",
                "common.search": "Rechercher",
                "common.loading": "Chargement...",
                "common.error": "Erreur",
                "common.success": "Succès",
                "common.confirm": "Confirmer",
                "common.yes": "Oui",
                "common.no": "Non",
                
                # Navigation
                "nav.dashboard": "Tableau de Bord",
                "nav.agents": "Agents",
                "nav.documents": "Documents",
                "nav.analytics": "Analytique",
                "nav.settings": "Paramètres",
                "nav.marketplace": "Marché",
                
                # Dashboard
                "dashboard.welcome": "Bienvenue, {name}!",
            },
            "de": {
                # Common
                "common.save": "Speichern",
                "common.cancel": "Abbrechen",
                "common.delete": "Löschen",
                "common.edit": "Bearbeiten",
                "common.create": "Erstellen",
                "common.search": "Suchen",
                "common.loading": "Laden...",
                "common.error": "Fehler",
                "common.success": "Erfolg",
                "common.confirm": "Bestätigen",
                "common.yes": "Ja",
                "common.no": "Nein",
                
                # Navigation
                "nav.dashboard": "Dashboard",
                "nav.agents": "Agenten",
                "nav.documents": "Dokumente",
                "nav.analytics": "Analytik",
                "nav.settings": "Einstellungen",
                "nav.marketplace": "Marktplatz",
                
                # Dashboard
                "dashboard.welcome": "Willkommen zurück, {name}!",
            },
            "ja": {
                # Common
                "common.save": "保存",
                "common.cancel": "キャンセル",
                "common.delete": "削除",
                "common.edit": "編集",
                "common.create": "作成",
                "common.search": "検索",
                "common.loading": "読み込み中...",
                "common.error": "エラー",
                "common.success": "成功",
                "common.confirm": "確認",
                "common.yes": "はい",
                "common.no": "いいえ",
                
                # Navigation
                "nav.dashboard": "ダッシュボード",
                "nav.agents": "エージェント",
                "nav.documents": "ドキュメント",
                "nav.analytics": "分析",
                "nav.settings": "設定",
                "nav.marketplace": "マーケットプレイス",
                
                # Dashboard
                "dashboard.welcome": "おかえりなさい、{name}さん！",
            },
            "zh": {
                # Common
                "common.save": "保存",
                "common.cancel": "取消",
                "common.delete": "删除",
                "common.edit": "编辑",
                "common.create": "创建",
                "common.search": "搜索",
                "common.loading": "加载中...",
                "common.error": "错误",
                "common.success": "成功",
                "common.confirm": "确认",
                "common.yes": "是",
                "common.no": "否",
                
                # Navigation
                "nav.dashboard": "仪表板",
                "nav.agents": "代理",
                "nav.documents": "文档",
                "nav.analytics": "分析",
                "nav.settings": "设置",
                "nav.marketplace": "市场",
                
                # Dashboard
                "dashboard.welcome": "欢迎回来，{name}！",
            },
        }
    
    def translate(
        self,
        key: str,
        language: SupportedLanguage = SupportedLanguage.EN,
        params: Dict[str, Any] = None,
    ) -> str:
        """Translate a key to the specified language."""
        lang_code = language.value
        
        # Try requested language
        if lang_code in self._translations:
            if key in self._translations[lang_code]:
                text = self._translations[lang_code][key]
                return self._interpolate(text, params)
        
        # Fallback to English
        fallback_code = self._fallback_language.value
        if fallback_code in self._translations:
            if key in self._translations[fallback_code]:
                text = self._translations[fallback_code][key]
                return self._interpolate(text, params)
        
        # Return key if not found
        return key
    
    def _interpolate(self, text: str, params: Dict[str, Any] = None) -> str:
        """Interpolate parameters into text."""
        if not params:
            return text
        
        for key, value in params.items():
            text = text.replace(f"{{{key}}}", str(value))
        
        return text
    
    def add_translations(self, language: str, translations: Dict[str, str]):
        """Add translations for a language."""
        if language not in self._translations:
            self._translations[language] = {}
        
        self._translations[language].update(translations)
    
    def get_available_languages(self) -> List[Dict[str, str]]:
        """Get list of available languages."""
        return [
            {"code": "en", "name": "English", "native_name": "English"},
            {"code": "es", "name": "Spanish", "native_name": "Español"},
            {"code": "fr", "name": "French", "native_name": "Français"},
            {"code": "de", "name": "German", "native_name": "Deutsch"},
            {"code": "ja", "name": "Japanese", "native_name": "日本語"},
            {"code": "zh", "name": "Chinese", "native_name": "中文"},
        ]


class ComplianceManager:
    """
    Compliance management for different regions.
    
    Handles:
    - GDPR (EU)
    - CCPA (California)
    - SOC2
    - PCI-DSS
    """
    
    def __init__(self):
        self._requirements: Dict[str, ComplianceRequirement] = {}
        self.logger = structlog.get_logger()
        
        self._init_requirements()
    
    def _init_requirements(self):
        """Initialize compliance requirements."""
        requirements = [
            # GDPR
            ComplianceRequirement(
                id="gdpr-consent",
                name="GDPR - User Consent",
                description="Obtain explicit consent for data processing",
                region=ComplianceRegion.EU,
                category="data_privacy",
                consent_required=True,
                validation_rules=["consent_checkbox_checked", "consent_timestamp_recorded"],
            ),
            ComplianceRequirement(
                id="gdpr-data-retention",
                name="GDPR - Data Retention",
                description="Delete personal data after retention period",
                region=ComplianceRegion.EU,
                category="data_privacy",
                data_retention_days=365,
            ),
            ComplianceRequirement(
                id="gdpr-right-to-erasure",
                name="GDPR - Right to Erasure",
                description="Allow users to request data deletion",
                region=ComplianceRegion.EU,
                category="data_privacy",
            ),
            ComplianceRequirement(
                id="gdpr-data-portability",
                name="GDPR - Data Portability",
                description="Allow users to export their data",
                region=ComplianceRegion.EU,
                category="data_privacy",
            ),
            
            # CCPA
            ComplianceRequirement(
                id="ccpa-disclosure",
                name="CCPA - Privacy Disclosure",
                description="Disclose data collection practices to California residents",
                region=ComplianceRegion.US,
                category="data_privacy",
            ),
            ComplianceRequirement(
                id="ccpa-opt-out",
                name="CCPA - Opt-Out of Sale",
                description="Allow users to opt out of data sale",
                region=ComplianceRegion.US,
                category="data_privacy",
            ),
            
            # Financial
            ComplianceRequirement(
                id="soc2-access-control",
                name="SOC2 - Access Control",
                description="Implement role-based access control",
                region=ComplianceRegion.GLOBAL,
                category="security",
                validation_rules=["rbac_enabled", "mfa_required"],
            ),
            ComplianceRequirement(
                id="soc2-audit-logging",
                name="SOC2 - Audit Logging",
                description="Maintain comprehensive audit logs",
                region=ComplianceRegion.GLOBAL,
                category="security",
                data_retention_days=90,
            ),
            ComplianceRequirement(
                id="pci-dss-encryption",
                name="PCI-DSS - Data Encryption",
                description="Encrypt cardholder data in transit and at rest",
                region=ComplianceRegion.GLOBAL,
                category="financial",
                validation_rules=["tls_1_2_or_higher", "aes_256_encryption"],
            ),
        ]
        
        for req in requirements:
            self._requirements[req.id] = req
    
    def get_requirements(
        self,
        region: Optional[ComplianceRegion] = None,
        category: Optional[str] = None,
    ) -> List[ComplianceRequirement]:
        """Get compliance requirements with filters."""
        reqs = list(self._requirements.values())
        
        if region:
            reqs = [r for r in reqs if r.region == region or r.region == ComplianceRegion.GLOBAL]
        
        if category:
            reqs = [r for r in reqs if r.category == category]
        
        return reqs
    
    def check_compliance(
        self,
        tenant_settings: Dict[str, Any],
        region: ComplianceRegion,
    ) -> Dict[str, Any]:
        """Check compliance status for a tenant."""
        requirements = self.get_requirements(region)
        
        results = {
            "region": region.value,
            "total_requirements": len(requirements),
            "passed": 0,
            "failed": 0,
            "warnings": 0,
            "details": [],
        }
        
        for req in requirements:
            status = self._check_requirement(req, tenant_settings)
            results["details"].append({
                "id": req.id,
                "name": req.name,
                "status": status,
                "is_mandatory": req.is_mandatory,
            })
            
            if status == "pass":
                results["passed"] += 1
            elif status == "fail" and req.is_mandatory:
                results["failed"] += 1
            else:
                results["warnings"] += 1
        
        results["compliant"] = results["failed"] == 0
        
        return results
    
    def _check_requirement(
        self,
        requirement: ComplianceRequirement,
        settings: Dict[str, Any],
    ) -> str:
        """Check a single requirement."""
        # Simple check - in production this would be more sophisticated
        if requirement.consent_required:
            if not settings.get("consent_enabled"):
                return "fail"
        
        if requirement.data_retention_days:
            retention = settings.get("data_retention_days", 0)
            if retention > requirement.data_retention_days:
                return "warning"
        
        for rule in requirement.validation_rules:
            if not settings.get(rule):
                return "fail"
        
        return "pass"


class InternationalizationService:
    """
    Main internationalization service.
    
    Coordinates translations, currencies, and compliance.
    """
    
    def __init__(self):
        self.translations = TranslationManager()
        self.compliance = ComplianceManager()
        self.logger = structlog.get_logger()
    
    def get_locale(
        self,
        language: SupportedLanguage = SupportedLanguage.EN,
        region: str = "US",
        currency: SupportedCurrency = SupportedCurrency.USD,
        timezone: str = "UTC",
    ) -> LocaleConfig:
        """Get a complete locale configuration."""
        # Get currency format
        currency_format = CURRENCY_FORMATS.get(
            currency.value,
            CURRENCY_FORMATS["USD"]
        )
        
        # Get date format based on region
        region_lower = region.lower()
        if region_lower in DATE_FORMATS:
            date_format = DATE_FORMATS[region_lower]
        elif region_lower in ["us", "usa", "united states"]:
            date_format = DATE_FORMATS["us"]
        elif region_lower in ["gb", "uk", "united kingdom"]:
            date_format = DATE_FORMATS["uk"]
        elif region_lower in ["eu", "europe", "de", "fr", "it", "es"]:
            date_format = DATE_FORMATS["eu"]
        elif region_lower in ["jp", "japan"]:
            date_format = DATE_FORMATS["jp"]
        elif region_lower in ["cn", "china"]:
            date_format = DATE_FORMATS["cn"]
        else:
            date_format = DATE_FORMATS["iso"]
        
        return LocaleConfig(
            language=language,
            region=region,
            currency=currency_format,
            date_format=date_format,
            timezone=timezone,
        )
    
    def format_currency(
        self,
        amount: float,
        currency: SupportedCurrency = SupportedCurrency.USD,
    ) -> str:
        """Format an amount in a currency."""
        fmt = CURRENCY_FORMATS.get(currency.value, CURRENCY_FORMATS["USD"])
        return fmt.format(amount)
    
    def convert_currency(
        self,
        amount: float,
        from_currency: SupportedCurrency,
        to_currency: SupportedCurrency,
    ) -> float:
        """Convert between currencies (mock rates)."""
        # Mock exchange rates relative to USD
        rates_to_usd = {
            SupportedCurrency.USD: 1.0,
            SupportedCurrency.EUR: 1.08,
            SupportedCurrency.GBP: 1.27,
            SupportedCurrency.JPY: 0.0067,
            SupportedCurrency.CNY: 0.14,
            SupportedCurrency.CAD: 0.74,
            SupportedCurrency.AUD: 0.65,
            SupportedCurrency.CHF: 1.13,
            SupportedCurrency.BRL: 0.20,
            SupportedCurrency.INR: 0.012,
            SupportedCurrency.MXN: 0.058,
            SupportedCurrency.SGD: 0.75,
            SupportedCurrency.HKD: 0.13,
        }
        
        usd_amount = amount * rates_to_usd.get(from_currency, 1.0)
        to_rate = rates_to_usd.get(to_currency, 1.0)
        
        return usd_amount / to_rate
    
    def t(
        self,
        key: str,
        language: SupportedLanguage = SupportedLanguage.EN,
        **params
    ) -> str:
        """Shorthand for translate."""
        return self.translations.translate(key, language, params)


# Global i18n service
_i18n_service: Optional[InternationalizationService] = None


def get_i18n() -> InternationalizationService:
    """Get the global i18n service."""
    global _i18n_service
    if _i18n_service is None:
        _i18n_service = InternationalizationService()
    return _i18n_service


def t(key: str, language: str = "en", **params) -> str:
    """Shorthand translation function."""
    service = get_i18n()
    try:
        lang = SupportedLanguage(language)
    except ValueError:
        lang = SupportedLanguage.EN
    return service.t(key, lang, **params)
