from langchain_core.prompts import ChatPromptTemplate
from core.llm_factory import get_llm
from contracts import RouteDecision
from core.config_loader import (
    build_routing_rules, get_follow_up_keywords, get_domain_name, get_routes
)

class RouterAgent:
    def __init__(self):
        self.llm = get_llm()
        self.structured_llm = self.llm.with_structured_output(RouteDecision)
        
        # بناء الـ routing rules ديناميكياً من الـ config
        routing_rules = build_routing_rules()
        follow_up_keywords = ", ".join(
            [f"'{kw}'" for kw in get_follow_up_keywords()]
        )
        domain_name = get_domain_name("en")
        
        # بناء قائمة الـ route names للـ prompt
        route_names = ", ".join([f"'{r['name']}'" for r in get_routes()])
        
        self.prompt = ChatPromptTemplate.from_messages([
            ("system", f"""You are a high-level AI Router. Analyze the user query WITH the conversation context below.

            CONVERSATION CONTEXT (last few messages):
            {{conversation_context}}

            ACTIVE TOPIC: {{current_topic}}

            DOMAIN: {domain_name}
            VALID ROUTES: {route_names}

            ROUTING RULES:
            {routing_rules}

            CRITICAL FOLLOW-UP RULE:
            - If the user says something like {follow_up_keywords} and there is an ACTIVE TOPIC, 
              route to 'rag_path' and set optimized_keyword to the ACTIVE TOPIC value.
            - If the query is a follow-up but no active topic exists, route to 'general_chat'."""),
            ("human", "{query}")
        ])
        self.chain = self.prompt | self.structured_llm

    def decide(self, query_obj, conversation_context="", current_topic="None"):
        return self.chain.invoke({
            "query": query_obj.query_text,
            "conversation_context": conversation_context if conversation_context else "No previous messages.",
            "current_topic": current_topic if current_topic else "None"
        })