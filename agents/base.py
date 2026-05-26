import os
from typing import List, Dict, Any, Optional
from loguru import logger

class BaseAgent:
    """
    Base class for all agents. Now decoupled from the LLM instance to 
    allow for dynamic model swapping by the orchestrator.
    """
    def __init__(self, name: str, system_prompt: str = ""):
        self.name = name
        self.system_prompt = system_prompt
        self.history: List[Dict[str, str]] = []

    def chat(self, prompt: str, llm: Any) -> str:
        """
        Inference using a provided LLM instance (e.g., from ModelManager).
        """
        if not llm:
            logger.error(f"Agent {self.name} received no LLM for inference.")
            return "Error: LLM not available."

        messages = [{"role": "system", "content": self.system_prompt}]
        for h in self.history:
            messages.append(h)
        messages.append({"role": "user", "content": prompt})

        try:
            response = llm.create_chat_completion(
                messages=messages,
                max_tokens=1024,
                temperature=0.7
            )
            reply = response['choices'][0]['message']['content']
            
            # Keep history manageable
            self.history.append({"role": "user", "content": prompt})
            self.history.append({"role": "assistant", "content": reply})
            if len(self.history) > 10:
                self.history = self.history[-10:]
                
            return reply
        except Exception as e:
            logger.error(f"Error during LLM inference for {self.name}: {e}")
            return f"Error: {e}"

    def execute_tool(self, tool_name: str, **kwargs) -> Any:
        """
        Framework for tool execution.
        """
        method = getattr(self, f"tool_{tool_name}", None)
        if method:
            return method(**kwargs)
        else:
            raise AttributeError(f"Tool {tool_name} not found in agent {self.name}")

