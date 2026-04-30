"""
Comprehensive Test Suite for Financial Multi-Agent Analyst Platform
FINAL VERSION with correct class names.
"""
import asyncio
import sys
from datetime import datetime
from typing import Dict, Any

test_results: Dict[str, Dict[str, Any]] = {}

def record_test(category: str, test_name: str, passed: bool, error: str = None):
    if category not in test_results:
        test_results[category] = {"passed": 0, "failed": 0, "tests": []}
    test_results[category]["tests"].append({"name": test_name, "passed": passed, "error": error})
    if passed:
        test_results[category]["passed"] += 1
        print(f"  [PASS] {test_name}")
    else:
        test_results[category]["failed"] += 1
        print(f"  [FAIL] {test_name}: {error}")

def test_category(name: str):
    print(f"\n{'='*60}\nTesting: {name}\n{'='*60}")

def test_core_infrastructure():
    test_category("Stage 1: Core Infrastructure")
    try:
        from app.agents.base import BaseAgent, AgentCapability
        record_test("core", "Import BaseAgent", True)
        record_test("core", f"AgentCapability has {len(list(AgentCapability))} values", len(list(AgentCapability)) >= 5)
    except Exception as e:
        record_test("core", "Import BaseAgent", False, str(e))
    try:
        from app.agents.registry import AgentRegistry
        record_test("core", "AgentRegistry created", AgentRegistry() is not None)
    except Exception as e:
        record_test("core", "Agent Registry", False, str(e))
    try:
        from app.core.config import get_settings
        settings = get_settings()
        record_test("core", "Config settings loaded", settings is not None)
    except Exception as e:
        record_test("core", "Config settings", False, str(e))

def test_document_processing():
    test_category("Stage 2: Document Processing")
    try:
        from app.integrations.documents.processor import UniversalDocumentProcessor
        record_test("documents", "UniversalDocumentProcessor", UniversalDocumentProcessor() is not None)
    except Exception as e:
        record_test("documents", "UniversalDocumentProcessor", False, str(e))
    try:
        from app.services.extraction import ExtractionService
        record_test("documents", "ExtractionService", ExtractionService() is not None)
    except Exception as e:
        record_test("documents", "ExtractionService", False, str(e))
    try:
        from app.services.ocr import OCRService
        record_test("documents", "OCR Service", OCRService() is not None)
    except Exception as e:
        record_test("documents", "OCR Service", False, str(e))

def test_orchestration():
    test_category("Stage 3: Multi-Agent Orchestration")
    try:
        from app.agents.orchestrator import Orchestrator
        record_test("orchestration", "Orchestrator", Orchestrator() is not None)
    except Exception as e:
        record_test("orchestration", "Orchestrator", False, str(e))
    try:
        from app.agents.orchestrator import SupervisorOrchestrator
        record_test("orchestration", "SupervisorOrchestrator import", True)
    except Exception as e:
        record_test("orchestration", "SupervisorOrchestrator", False, str(e))

def test_integrations():
    test_category("Stage 4: Integrations")
    try:
        from app.integrations import list_connectors, get_connector_class
        connectors = list_connectors()
        record_test("integrations", f"Connector registry has {len(connectors)} connectors", len(connectors) >= 10)
        for conn_name in ["quickbooks", "xero", "salesforce", "slack", "hubspot", "plaid"]:
            record_test("integrations", f"{conn_name.title()} connector", get_connector_class(conn_name) is not None)
    except Exception as e:
        record_test("integrations", "Connector registry", False, str(e))

def test_security():
    test_category("Stage 5: Security")
    try:
        from app.core.security import create_access_token, verify_password, get_password_hash
        record_test("security", "Security functions imported", True)
        hashed = get_password_hash("test_password")
        record_test("security", "Password hashing works", len(hashed) > 20)
        record_test("security", "Password verification works", verify_password("test_password", hashed))
        token = create_access_token(data={"sub": "test@example.com"})
        record_test("security", "JWT token creation works", len(token) > 50)
    except Exception as e:
        record_test("security", "Security functions", False, str(e))

def test_advanced_agents():
    test_category("Stage 6: Advanced Agents")
    try:
        from app.agents.intelligence.sales_performance import SalesPerformanceAgent
        record_test("advanced", "SalesPerformanceAgent", True)
    except Exception as e:
        record_test("advanced", "SalesPerformanceAgent", False, str(e))
    try:
        from app.agents.intelligence.market_intelligence import MarketIntelligenceAgent
        record_test("advanced", "MarketIntelligenceAgent", True)
    except Exception as e:
        record_test("advanced", "MarketIntelligenceAgent", False, str(e))

def test_agent_builder():
    test_category("Stage 7: Agent Builder Studio")
    try:
        from app.agents.builder import get_template_library, TemplateCategory
        library = get_template_library()
        record_test("builder", f"Template library has {len(library.list_templates())} templates", len(library.list_templates()) >= 5)
        record_test("builder", f"TemplateCategory has {len(list(TemplateCategory))} values", len(list(TemplateCategory)) >= 3)
    except Exception as e:
        record_test("builder", "Template library", False, str(e))
    try:
        from app.agents.builder import get_version_control
        vc = get_version_control()
        record_test("builder", "Version control", vc is not None)
        record_test("builder", "Has create_agent method", hasattr(vc, 'create_agent'))
    except Exception as e:
        record_test("builder", "Version control", False, str(e))
    try:
        from app.agents.builder import get_workflow_engine, ExecutionStatus
        record_test("builder", "Workflow engine", get_workflow_engine() is not None)
        record_test("builder", f"ExecutionStatus has {len(list(ExecutionStatus))} values", len(list(ExecutionStatus)) >= 4)
    except Exception as e:
        record_test("builder", "Workflow engine", False, str(e))

def test_analytics():
    test_category("Stage 8: Analytics & Reporting")
    try:
        from app.analytics import get_analytics_engine
        engine = get_analytics_engine()
        record_test("analytics", "Analytics engine", engine is not None)
        engine.record_metric("test_metric", 100.0)
        record_test("analytics", "Can record metrics", True)
        record_test("analytics", f"Has {len(engine.get_kpis())} KPIs", len(engine.get_kpis()) >= 4)
    except Exception as e:
        record_test("analytics", "Analytics engine", False, str(e))
    try:
        from app.analytics import get_dashboard_manager, DashboardType
        record_test("analytics", f"Dashboard manager has {len(get_dashboard_manager().list_dashboards())} dashboards", True)
        record_test("analytics", f"DashboardType has {len(list(DashboardType))} types", len(list(DashboardType)) >= 5)
    except Exception as e:
        record_test("analytics", "Dashboards", False, str(e))
    try:
        from app.analytics import get_report_generator, ReportFormat
        record_test("analytics", f"Report generator has {len(get_report_generator().list_templates())} templates", True)
        record_test("analytics", f"ReportFormat has {len(list(ReportFormat))} formats", len(list(ReportFormat)) >= 4)
    except Exception as e:
        record_test("analytics", "Reports", False, str(e))
    try:
        from app.analytics import get_insight_engine
        record_test("analytics", "Insight engine", get_insight_engine() is not None)
    except Exception as e:
        record_test("analytics", "Insights", False, str(e))

def test_scale_optimization():
    test_category("Stage 9: Scale & Optimization")
    try:
        from app.core.caching import get_cache_manager, CacheStrategy
        record_test("scale", "Cache manager", get_cache_manager() is not None)
        record_test("scale", f"CacheStrategy has {len(list(CacheStrategy))} strategies", len(list(CacheStrategy)) >= 3)
    except Exception as e:
        record_test("scale", "Caching", False, str(e))
    async def test_async_cache():
        from app.core.caching import get_cache_manager
        manager = get_cache_manager()
        await manager.set("test_key", "test_value", ttl_seconds=60)
        return await manager.get("test_key") == "test_value"
    try:
        record_test("scale", "Async cache operations", asyncio.run(test_async_cache()))
    except Exception as e:
        record_test("scale", "Async cache operations", False, str(e))
    try:
        from app.core.database_optimization import get_connection_pool, get_query_optimizer
        record_test("scale", "Connection pool", get_connection_pool() is not None)
        optimizer = get_query_optimizer()
        record_test("scale", "Query optimizer", optimizer is not None)
        record_test("scale", "Query analysis works", optimizer.analyze_query("SELECT * FROM users") is not None)
    except Exception as e:
        record_test("scale", "Database optimization", False, str(e))
    try:
        from app.marketplace import get_marketplace
        marketplace = get_marketplace()
        agents, total = marketplace.list_agents()
        record_test("scale", f"Marketplace has {total} agents", total >= 3)
        record_test("scale", f"Marketplace has {len(marketplace.get_categories())} categories", True)
    except Exception as e:
        record_test("scale", "Marketplace", False, str(e))
    try:
        from app.core.i18n import get_i18n, t, SupportedLanguage, SupportedCurrency
        i18n = get_i18n()
        record_test("scale", f"i18n supports {len(i18n.translations.get_available_languages())} languages", True)
        record_test("scale", f"i18n supports {len(list(SupportedCurrency))} currencies", len(list(SupportedCurrency)) >= 10)
        record_test("scale", "Translation EN", t("common.save", "en") == "Save")
        record_test("scale", "Translation ES", t("common.save", "es") == "Guardar")
        record_test("scale", "Currency formatting", "$" in i18n.format_currency(1234.56, SupportedCurrency.USD))
    except Exception as e:
        record_test("scale", "i18n", False, str(e))
    try:
        from app.core.i18n import ComplianceRegion
        from app.core.i18n import get_i18n
        record_test("scale", f"GDPR has {len(get_i18n().compliance.get_requirements(ComplianceRegion.EU))} requirements", True)
    except Exception as e:
        record_test("scale", "Compliance", False, str(e))
    try:
        from app.core.performance import get_performance_monitor, get_auto_scaler, MetricType
        monitor = get_performance_monitor()
        record_test("scale", "Performance monitor", monitor is not None)
        monitor.record_metric(MetricType.CPU, 45.0, "%")
        record_test("scale", "Performance summary", "metrics" in monitor.get_summary())
        record_test("scale", f"Auto-scaler has {len(get_auto_scaler().get_rules())} rules", len(get_auto_scaler().get_rules()) >= 2)
    except Exception as e:
        record_test("scale", "Performance monitoring", False, str(e))

def test_api_endpoints():
    test_category("API Endpoints")
    api_modules = [
        ("app.api.v1.agents", "agents"), ("app.api.v1.documents", "documents"),
        ("app.api.v1.integrations", "integrations"), ("app.api.v1.analytics", "analytics"),
        ("app.api.v1.agent_builder", "agent_builder"), ("app.api.v1.marketplace", "marketplace"),
        ("app.api.v1.advanced_agents", "advanced_agents"),
    ]
    for module_path, name in api_modules:
        try:
            module = __import__(module_path, fromlist=['router'])
            record_test("api", f"{name} API router", hasattr(module, 'router'))
        except Exception as e:
            record_test("api", f"{name} API", False, str(e))

def print_summary():
    print("\n" + "="*60 + "\nTEST SUMMARY\n" + "="*60)
    total_passed = sum(r["passed"] for r in test_results.values())
    total_failed = sum(r["failed"] for r in test_results.values())
    for category, results in test_results.items():
        status = "[PASS]" if results["failed"] == 0 else "[FAIL]"
        print(f"{status} {category}: {results['passed']} passed, {results['failed']} failed")
    print("-"*60)
    total = total_passed + total_failed
    print(f"Total: {total_passed}/{total} tests passed ({total_passed/total*100:.1f}%)")
    if total_failed == 0:
        print("\nALL TESTS PASSED!")
    else:
        print(f"\n{total_failed} tests failed:")
        for cat, res in test_results.items():
            for test in res["tests"]:
                if not test["passed"]:
                    print(f"  - {cat}/{test['name']}: {test['error']}")
    return total_failed == 0

def run_all_tests():
    print("="*60 + "\nFINANCIAL MULTI-AGENT ANALYST - FULL TEST SUITE\n" + "="*60)
    print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    test_core_infrastructure()
    test_document_processing()
    test_orchestration()
    test_integrations()
    test_security()
    test_advanced_agents()
    test_agent_builder()
    test_analytics()
    test_scale_optimization()
    test_api_endpoints()
    success = print_summary()
    print(f"\nCompleted at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(run_all_tests())
