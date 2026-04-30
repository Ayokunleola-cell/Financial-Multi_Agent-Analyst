"""
Agent Marketplace
Platform for community agent contributions, ratings, and revenue sharing.
"""
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import uuid
import structlog

logger = structlog.get_logger()


class AgentStatus(str, Enum):
    """Agent marketplace status."""
    DRAFT = "draft"
    PENDING_REVIEW = "pending_review"
    APPROVED = "approved"
    REJECTED = "rejected"
    DEPRECATED = "deprecated"
    SUSPENDED = "suspended"


class PricingModel(str, Enum):
    """Agent pricing models."""
    FREE = "free"
    ONE_TIME = "one_time"
    SUBSCRIPTION = "subscription"
    USAGE_BASED = "usage_based"


class CategoryType(str, Enum):
    """Agent categories."""
    FINANCIAL = "financial"
    SALES = "sales"
    MARKETING = "marketing"
    HR = "hr"
    OPERATIONS = "operations"
    CUSTOMER_SERVICE = "customer_service"
    ANALYTICS = "analytics"
    INTEGRATION = "integration"
    AUTOMATION = "automation"
    OTHER = "other"


@dataclass
class AgentReview:
    """A review for a marketplace agent."""
    id: str
    agent_id: str
    user_id: str
    user_name: str
    rating: int  # 1-5
    title: str
    content: str
    helpful_count: int = 0
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "agent_id": self.agent_id,
            "user_name": self.user_name,
            "rating": self.rating,
            "title": self.title,
            "content": self.content,
            "helpful_count": self.helpful_count,
            "created_at": self.created_at.isoformat(),
        }


@dataclass
class AgentPricing:
    """Pricing configuration for an agent."""
    model: PricingModel
    price: float = 0.0
    currency: str = "USD"
    billing_period: str = "monthly"  # monthly, yearly, per_execution
    trial_days: int = 0
    usage_unit: str = "execution"  # For usage-based
    usage_rate: float = 0.0  # Per unit cost
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "model": self.model.value,
            "price": self.price,
            "currency": self.currency,
            "billing_period": self.billing_period,
            "trial_days": self.trial_days,
            "usage_unit": self.usage_unit,
            "usage_rate": self.usage_rate,
        }


@dataclass
class AgentVersion:
    """A version of a marketplace agent."""
    version: str
    changelog: str
    workflow_snapshot: Dict[str, Any]
    config_snapshot: Dict[str, Any]
    released_at: datetime = field(default_factory=datetime.utcnow)
    is_latest: bool = True
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "version": self.version,
            "changelog": self.changelog,
            "released_at": self.released_at.isoformat(),
            "is_latest": self.is_latest,
        }


@dataclass
class AgentContributor:
    """Information about an agent contributor."""
    id: str
    name: str
    email: str
    company: Optional[str] = None
    bio: Optional[str] = None
    website: Optional[str] = None
    avatar_url: Optional[str] = None
    verified: bool = False
    join_date: datetime = field(default_factory=datetime.utcnow)
    
    # Stats
    agent_count: int = 0
    total_downloads: int = 0
    avg_rating: float = 0.0
    
    # Revenue
    revenue_share_percent: float = 70.0  # 70% to contributor
    total_earnings: float = 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "company": self.company,
            "bio": self.bio,
            "website": self.website,
            "avatar_url": self.avatar_url,
            "verified": self.verified,
            "agent_count": self.agent_count,
            "total_downloads": self.total_downloads,
            "avg_rating": self.avg_rating,
        }


@dataclass
class MarketplaceAgent:
    """An agent listed in the marketplace."""
    id: str
    name: str
    description: str
    long_description: str
    
    # Contributor
    contributor_id: str
    contributor_name: str
    
    # Classification
    category: CategoryType
    tags: List[str] = field(default_factory=list)
    
    # Status
    status: AgentStatus = AgentStatus.DRAFT
    featured: bool = False
    verified: bool = False
    
    # Pricing
    pricing: AgentPricing = field(default_factory=lambda: AgentPricing(model=PricingModel.FREE))
    
    # Media
    icon: str = "🤖"
    color: str = "#6366f1"
    screenshots: List[str] = field(default_factory=list)
    demo_url: Optional[str] = None
    
    # Versions
    current_version: str = "1.0.0"
    versions: List[AgentVersion] = field(default_factory=list)
    
    # Stats
    downloads: int = 0
    installs: int = 0
    avg_rating: float = 0.0
    review_count: int = 0
    
    # Requirements
    required_integrations: List[str] = field(default_factory=list)
    min_platform_version: str = "1.0.0"
    
    # Timestamps
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    published_at: Optional[datetime] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "long_description": self.long_description,
            "contributor_id": self.contributor_id,
            "contributor_name": self.contributor_name,
            "category": self.category.value,
            "tags": self.tags,
            "status": self.status.value,
            "featured": self.featured,
            "verified": self.verified,
            "pricing": self.pricing.to_dict(),
            "icon": self.icon,
            "color": self.color,
            "screenshots": self.screenshots,
            "demo_url": self.demo_url,
            "current_version": self.current_version,
            "downloads": self.downloads,
            "installs": self.installs,
            "avg_rating": self.avg_rating,
            "review_count": self.review_count,
            "required_integrations": self.required_integrations,
            "created_at": self.created_at.isoformat(),
            "published_at": self.published_at.isoformat() if self.published_at else None,
        }
    
    def to_summary(self) -> Dict[str, Any]:
        """Get summary for listing."""
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "contributor_name": self.contributor_name,
            "category": self.category.value,
            "icon": self.icon,
            "color": self.color,
            "pricing": self.pricing.to_dict(),
            "downloads": self.downloads,
            "avg_rating": self.avg_rating,
            "review_count": self.review_count,
            "featured": self.featured,
            "verified": self.verified,
        }


@dataclass
class Installation:
    """Record of an agent installation."""
    id: str
    agent_id: str
    tenant_id: str
    installed_by: str
    version: str
    status: str = "active"  # active, suspended, uninstalled
    installed_at: datetime = field(default_factory=datetime.utcnow)
    last_used: Optional[datetime] = None
    execution_count: int = 0
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "agent_id": self.agent_id,
            "tenant_id": self.tenant_id,
            "version": self.version,
            "status": self.status,
            "installed_at": self.installed_at.isoformat(),
            "execution_count": self.execution_count,
        }


class AgentMarketplace:
    """
    Agent marketplace management.
    
    Provides:
    - Agent listing and discovery
    - Installation management
    - Review system
    - Revenue sharing calculations
    """
    
    def __init__(self):
        self._agents: Dict[str, MarketplaceAgent] = {}
        self._contributors: Dict[str, AgentContributor] = {}
        self._reviews: Dict[str, List[AgentReview]] = {}  # agent_id -> reviews
        self._installations: Dict[str, List[Installation]] = {}  # tenant_id -> installations
        self.logger = structlog.get_logger()
        
        # Initialize with sample agents
        self._init_sample_agents()
    
    def _init_sample_agents(self):
        """Initialize with sample marketplace agents."""
        samples = [
            MarketplaceAgent(
                id="mkt-invoice-pro",
                name="Invoice Pro AI",
                description="Advanced invoice processing with 99% accuracy",
                long_description="""
                Invoice Pro AI is the most accurate invoice processing agent available.
                
                Features:
                - Multi-format support (PDF, image, email)
                - Automatic vendor matching
                - Duplicate detection
                - GL code suggestion
                - Approval workflow integration
                """,
                contributor_id="contrib-acme",
                contributor_name="Acme AI Labs",
                category=CategoryType.FINANCIAL,
                tags=["invoice", "ap", "automation", "ocr"],
                status=AgentStatus.APPROVED,
                featured=True,
                verified=True,
                pricing=AgentPricing(
                    model=PricingModel.USAGE_BASED,
                    usage_unit="invoice",
                    usage_rate=0.10,
                ),
                icon="📄",
                color="#10b981",
                downloads=5420,
                installs=1250,
                avg_rating=4.8,
                review_count=342,
                current_version="2.3.1",
                required_integrations=["quickbooks", "xero"],
            ),
            MarketplaceAgent(
                id="mkt-lead-scorer",
                name="Smart Lead Scorer",
                description="AI-powered lead qualification and scoring",
                long_description="""
                Smart Lead Scorer uses advanced ML to qualify leads instantly.
                
                Features:
                - 50+ scoring factors
                - CRM integration
                - Real-time updates
                - Custom scoring models
                """,
                contributor_id="contrib-datazn",
                contributor_name="DataZen",
                category=CategoryType.SALES,
                tags=["leads", "scoring", "crm", "sales"],
                status=AgentStatus.APPROVED,
                verified=True,
                pricing=AgentPricing(
                    model=PricingModel.SUBSCRIPTION,
                    price=99.0,
                    billing_period="monthly",
                    trial_days=14,
                ),
                icon="🎯",
                color="#3b82f6",
                downloads=3200,
                installs=890,
                avg_rating=4.6,
                review_count=178,
                current_version="1.8.0",
                required_integrations=["salesforce", "hubspot"],
            ),
            MarketplaceAgent(
                id="mkt-expense-wizard",
                name="Expense Wizard",
                description="Intelligent expense categorization and compliance",
                long_description="""
                Expense Wizard automates expense management end-to-end.
                
                Features:
                - Receipt scanning
                - Policy compliance checking
                - Automatic categorization
                - Manager routing
                """,
                contributor_id="contrib-fintech",
                contributor_name="FinTech Solutions",
                category=CategoryType.FINANCIAL,
                tags=["expense", "compliance", "receipts"],
                status=AgentStatus.APPROVED,
                pricing=AgentPricing(model=PricingModel.FREE),
                icon="💰",
                color="#f59e0b",
                downloads=8900,
                installs=3400,
                avg_rating=4.4,
                review_count=456,
                current_version="3.0.2",
            ),
            MarketplaceAgent(
                id="mkt-hr-onboard",
                name="HR Onboarding Bot",
                description="Streamline employee onboarding with automation",
                long_description="""
                Complete onboarding automation for new hires.
                
                Features:
                - Document collection
                - Account provisioning
                - Training scheduling
                - Progress tracking
                """,
                contributor_id="contrib-hrtech",
                contributor_name="HRTech Inc",
                category=CategoryType.HR,
                tags=["hr", "onboarding", "automation"],
                status=AgentStatus.APPROVED,
                pricing=AgentPricing(
                    model=PricingModel.ONE_TIME,
                    price=499.0,
                ),
                icon="👋",
                color="#8b5cf6",
                downloads=2100,
                installs=650,
                avg_rating=4.7,
                review_count=89,
                current_version="2.1.0",
                required_integrations=["google_workspace", "slack"],
            ),
            MarketplaceAgent(
                id="mkt-analytics-ai",
                name="Analytics AI",
                description="AI-powered business analytics and insights",
                long_description="""
                Get AI-generated insights from your business data.
                
                Features:
                - Anomaly detection
                - Trend forecasting
                - Natural language queries
                - Custom dashboards
                """,
                contributor_id="contrib-datazn",
                contributor_name="DataZen",
                category=CategoryType.ANALYTICS,
                tags=["analytics", "ai", "insights", "dashboard"],
                status=AgentStatus.APPROVED,
                featured=True,
                verified=True,
                pricing=AgentPricing(
                    model=PricingModel.SUBSCRIPTION,
                    price=199.0,
                    billing_period="monthly",
                    trial_days=7,
                ),
                icon="📊",
                color="#ec4899",
                downloads=4500,
                installs=1100,
                avg_rating=4.9,
                review_count=234,
                current_version="1.5.0",
            ),
        ]
        
        for agent in samples:
            self._agents[agent.id] = agent
    
    def list_agents(
        self,
        category: Optional[CategoryType] = None,
        search: Optional[str] = None,
        featured_only: bool = False,
        verified_only: bool = False,
        free_only: bool = False,
        sort_by: str = "downloads",  # downloads, rating, newest
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[List[MarketplaceAgent], int]:
        """List marketplace agents with filters."""
        agents = [a for a in self._agents.values() if a.status == AgentStatus.APPROVED]
        
        # Apply filters
        if category:
            agents = [a for a in agents if a.category == category]
        
        if search:
            search_lower = search.lower()
            agents = [
                a for a in agents
                if search_lower in a.name.lower()
                or search_lower in a.description.lower()
                or any(search_lower in tag for tag in a.tags)
            ]
        
        if featured_only:
            agents = [a for a in agents if a.featured]
        
        if verified_only:
            agents = [a for a in agents if a.verified]
        
        if free_only:
            agents = [a for a in agents if a.pricing.model == PricingModel.FREE]
        
        # Sort
        if sort_by == "downloads":
            agents = sorted(agents, key=lambda a: a.downloads, reverse=True)
        elif sort_by == "rating":
            agents = sorted(agents, key=lambda a: a.avg_rating, reverse=True)
        elif sort_by == "newest":
            agents = sorted(agents, key=lambda a: a.created_at, reverse=True)
        
        total = len(agents)
        agents = agents[offset:offset + limit]
        
        return agents, total
    
    def get_agent(self, agent_id: str) -> Optional[MarketplaceAgent]:
        """Get a specific agent."""
        return self._agents.get(agent_id)
    
    def get_featured_agents(self, limit: int = 6) -> List[MarketplaceAgent]:
        """Get featured agents."""
        featured = [
            a for a in self._agents.values()
            if a.status == AgentStatus.APPROVED and a.featured
        ]
        return sorted(featured, key=lambda a: a.downloads, reverse=True)[:limit]
    
    def get_popular_agents(self, limit: int = 10) -> List[MarketplaceAgent]:
        """Get most popular agents."""
        approved = [a for a in self._agents.values() if a.status == AgentStatus.APPROVED]
        return sorted(approved, key=lambda a: a.downloads, reverse=True)[:limit]
    
    def get_new_agents(self, limit: int = 10) -> List[MarketplaceAgent]:
        """Get newest agents."""
        approved = [a for a in self._agents.values() if a.status == AgentStatus.APPROVED]
        return sorted(approved, key=lambda a: a.created_at, reverse=True)[:limit]
    
    def submit_agent(
        self,
        contributor_id: str,
        name: str,
        description: str,
        long_description: str,
        category: CategoryType,
        workflow: Dict[str, Any],
        config: Dict[str, Any],
        pricing: AgentPricing,
        tags: List[str] = None,
        icon: str = "🤖",
        color: str = "#6366f1",
    ) -> MarketplaceAgent:
        """Submit an agent for marketplace listing."""
        agent_id = f"mkt-{uuid.uuid4().hex[:12]}"
        
        contributor = self._contributors.get(contributor_id)
        contributor_name = contributor.name if contributor else "Unknown"
        
        agent = MarketplaceAgent(
            id=agent_id,
            name=name,
            description=description,
            long_description=long_description,
            contributor_id=contributor_id,
            contributor_name=contributor_name,
            category=category,
            tags=tags or [],
            status=AgentStatus.PENDING_REVIEW,
            pricing=pricing,
            icon=icon,
            color=color,
            versions=[
                AgentVersion(
                    version="1.0.0",
                    changelog="Initial release",
                    workflow_snapshot=workflow,
                    config_snapshot=config,
                )
            ],
        )
        
        self._agents[agent_id] = agent
        
        self.logger.info(
            "agent_submitted",
            agent_id=agent_id,
            contributor_id=contributor_id
        )
        
        return agent
    
    def approve_agent(self, agent_id: str, reviewer_notes: str = "") -> bool:
        """Approve an agent for marketplace listing."""
        agent = self._agents.get(agent_id)
        if not agent:
            return False
        
        agent.status = AgentStatus.APPROVED
        agent.published_at = datetime.utcnow()
        agent.updated_at = datetime.utcnow()
        
        self.logger.info("agent_approved", agent_id=agent_id)
        
        return True
    
    def reject_agent(self, agent_id: str, reason: str) -> bool:
        """Reject an agent submission."""
        agent = self._agents.get(agent_id)
        if not agent:
            return False
        
        agent.status = AgentStatus.REJECTED
        agent.updated_at = datetime.utcnow()
        
        self.logger.info("agent_rejected", agent_id=agent_id, reason=reason)
        
        return True
    
    def install_agent(
        self,
        agent_id: str,
        tenant_id: str,
        user_id: str,
    ) -> Optional[Installation]:
        """Install an agent for a tenant."""
        agent = self._agents.get(agent_id)
        if not agent or agent.status != AgentStatus.APPROVED:
            return None
        
        installation_id = f"inst-{uuid.uuid4().hex[:12]}"
        
        installation = Installation(
            id=installation_id,
            agent_id=agent_id,
            tenant_id=tenant_id,
            installed_by=user_id,
            version=agent.current_version,
        )
        
        if tenant_id not in self._installations:
            self._installations[tenant_id] = []
        
        self._installations[tenant_id].append(installation)
        
        # Update agent stats
        agent.installs += 1
        agent.downloads += 1
        
        self.logger.info(
            "agent_installed",
            agent_id=agent_id,
            tenant_id=tenant_id,
            installation_id=installation_id
        )
        
        return installation
    
    def uninstall_agent(self, agent_id: str, tenant_id: str) -> bool:
        """Uninstall an agent for a tenant."""
        if tenant_id not in self._installations:
            return False
        
        for inst in self._installations[tenant_id]:
            if inst.agent_id == agent_id and inst.status == "active":
                inst.status = "uninstalled"
                
                agent = self._agents.get(agent_id)
                if agent:
                    agent.installs = max(0, agent.installs - 1)
                
                self.logger.info(
                    "agent_uninstalled",
                    agent_id=agent_id,
                    tenant_id=tenant_id
                )
                
                return True
        
        return False
    
    def get_installations(self, tenant_id: str) -> List[Installation]:
        """Get agent installations for a tenant."""
        installations = self._installations.get(tenant_id, [])
        return [i for i in installations if i.status == "active"]
    
    def add_review(
        self,
        agent_id: str,
        user_id: str,
        user_name: str,
        rating: int,
        title: str,
        content: str,
    ) -> Optional[AgentReview]:
        """Add a review for an agent."""
        agent = self._agents.get(agent_id)
        if not agent:
            return None
        
        review_id = f"rev-{uuid.uuid4().hex[:12]}"
        
        review = AgentReview(
            id=review_id,
            agent_id=agent_id,
            user_id=user_id,
            user_name=user_name,
            rating=max(1, min(5, rating)),
            title=title,
            content=content,
        )
        
        if agent_id not in self._reviews:
            self._reviews[agent_id] = []
        
        self._reviews[agent_id].append(review)
        
        # Update agent rating
        reviews = self._reviews[agent_id]
        agent.review_count = len(reviews)
        agent.avg_rating = sum(r.rating for r in reviews) / len(reviews)
        
        self.logger.info(
            "review_added",
            agent_id=agent_id,
            rating=rating
        )
        
        return review
    
    def get_reviews(
        self,
        agent_id: str,
        limit: int = 20,
        offset: int = 0,
    ) -> List[AgentReview]:
        """Get reviews for an agent."""
        reviews = self._reviews.get(agent_id, [])
        reviews = sorted(reviews, key=lambda r: r.created_at, reverse=True)
        return reviews[offset:offset + limit]
    
    def calculate_revenue_share(
        self,
        agent_id: str,
        period_start: datetime,
        period_end: datetime,
    ) -> Dict[str, Any]:
        """Calculate revenue share for an agent."""
        agent = self._agents.get(agent_id)
        if not agent:
            return {"error": "Agent not found"}
        
        contributor = self._contributors.get(agent.contributor_id)
        revenue_share_percent = contributor.revenue_share_percent if contributor else 70.0
        
        # Mock revenue calculation
        # In production, this would query actual transaction data
        gross_revenue = agent.downloads * agent.pricing.price if agent.pricing.price > 0 else 0
        
        platform_fee = gross_revenue * (1 - revenue_share_percent / 100)
        contributor_earnings = gross_revenue - platform_fee
        
        return {
            "agent_id": agent_id,
            "period": {
                "start": period_start.isoformat(),
                "end": period_end.isoformat(),
            },
            "gross_revenue": gross_revenue,
            "platform_fee": platform_fee,
            "contributor_earnings": contributor_earnings,
            "revenue_share_percent": revenue_share_percent,
        }
    
    def get_categories(self) -> List[Dict[str, Any]]:
        """Get all categories with agent counts."""
        categories = []
        
        for cat in CategoryType:
            count = len([
                a for a in self._agents.values()
                if a.category == cat and a.status == AgentStatus.APPROVED
            ])
            categories.append({
                "id": cat.value,
                "name": cat.value.replace("_", " ").title(),
                "count": count,
            })
        
        return sorted(categories, key=lambda c: c["count"], reverse=True)


# Global marketplace instance
_marketplace: Optional[AgentMarketplace] = None


def get_marketplace() -> AgentMarketplace:
    """Get the global marketplace instance."""
    global _marketplace
    if _marketplace is None:
        _marketplace = AgentMarketplace()
    return _marketplace
