import os
from dotenv import load_dotenv
from langchain_community.tools.tavily_search import TavilySearchResults
from core.config_loader import get_search_config

load_dotenv()

def get_web_search_tool():
    """تهيئة أداة البحث Tavily بإعدادات من الـ config"""
    search_cfg = get_search_config()
    return TavilySearchResults(max_results=search_cfg.get("max_results", 3))