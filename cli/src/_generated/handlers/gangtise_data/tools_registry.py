# GENERATED FILE. Do not edit. Source: skills/openapi/gangtise-data/scripts/tools_registry.py
# Regenerate: python3 scripts/generate.py
"""Leaf tool handlers for this skill."""
from .company_indicator import company_indicator_data as company_indicator
from .concept import concept_data as concept
from .constituents import constituents_data as constituents
from .earning_forecast import earning_forecast_data as earning_forecast
from .financial import financial_data as financial
from .fund_flow import fund_flow_data as fund_flow
from .fx import fx_data as fx
from .industry_indicator import industry_indicator_data as industry_indicator
from .main_business import main_business_data as main_business
from .quote import quote_data as quote
from .security import security_search as security
from .shareholder import shareholder_data as shareholder
from .valuation import valuation_data as valuation

TOOL_HANDLERS = {
    "constituents": constituents,
    "block_constituents": constituents,  # 兼容旧名
    "company_indicator": company_indicator,
    "concept": concept,
    "earning_forecast": earning_forecast,
    "financial": financial,
    "fund_flow": fund_flow,
    "fx": fx,
    "industry_indicator": industry_indicator,
    "main_business": main_business,
    "quote": quote,
    "security": security,
    "shareholder": shareholder,
    "valuation": valuation,
}
