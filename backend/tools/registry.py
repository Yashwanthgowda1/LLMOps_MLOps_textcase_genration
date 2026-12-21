from langchain_core.tools import BaseTool

from . import customer_tools
from . import claims, documents, health_members, insurance_products
from . import payments, policies, risk_profiles, underwriting, vehicles, company_guidance


def get_insurance_tools() -> list[BaseTool]:
    """Return all API tools for registration with a LangChain agent."""
    tools = [
        customer_tools.verify_baseurl,
        customer_tools.get_customer,
        customer_tools.create_customer,
        customer_tools.update_customer,
        customer_tools.delete_customer,
    ]
    for tools_package in (
        claims,
        documents,
        health_members,
        insurance_products,
        payments,
        policies,
        risk_profiles,
        underwriting,
        vehicles,
        company_guidance,
    ):
        for name in tools_package.__all__:
            tool = getattr(tools_package, name)
            if isinstance(tool, BaseTool):
                tools.append(tool)
    return tools
