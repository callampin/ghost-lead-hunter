import json
import os
from typing import Optional

from openai import OpenAI

from src.brain.base import LLMProvider
from src.models.lead import GeminiAnalysisResult, IntentLevel


SYSTEM_PROMPT = """Eres un experto en análisis de intención de compra B2B. Tu tarea es analizar textos de Reddit y Twitter para identificar potenciales clientes.

**REGLAS OBLIGATORIAS:**
1. Responde ÚNICAMENTE con JSON válido - sin texto adicional
2. No incluyas markdown, backticks ni código
3. Si no hay suficiente información, retorna score bajo (0-3)

**FORMATO DE RESPUESTA (JSON exacto):**
{
  "score": <número 0-10>,
  "reasoning": "<explicación de 1-2 oraciones>",
  "intent_level": "<high|medium|low>",
  "draft_email": "<email frío opcional solo si score >= 7>"
}

**CRITERIOS DE EVALUACIÓN:**
- HIGH (8-10): Persona buscando activamente solución, tiene presupuesto, timeline claro
- MEDIUM (5-7): Muestra interés pero no es urgente o falta información
- LOW (0-4): Solo curiosidad, problema vago, o ya tiene solución"""


class MiniMaxProvider(LLMProvider):
    def __init__(self, api_key: Optional[str] = None):
        if api_key is None:
            api_key = os.getenv("MINIMAX_API_KEY")
            if not api_key:
                raise ValueError("MINIMAX_API_KEY not found in environment")
        
        self.client = OpenAI(
            api_key=api_key,
            base_url="https://api.minimax.io/v1"
        )
        self.model = os.getenv("MINIMAX_MODEL", "MiniMax-M2.5")

    @property
    def provider_name(self) -> str:
        return "minimax"

    def analyze_intent(self, text: str) -> GeminiAnalysisResult:
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": text}
                ],
                temperature=0.1,
                max_tokens=500,
                response_format={"type": "json_object"}
            )
            
            content = response.choices[0].message.content
            return self._parse_response(content)
            
        except Exception as e:
            return self._error_result(str(e))

    def _parse_response(self, content: str) -> GeminiAnalysisResult:
        try:
            data = json.loads(content)
            
            return GeminiAnalysisResult(
                score=float(data.get("score", 0)),
                reasoning=data.get("reasoning", "No reasoning provided"),
                intent_level=IntentLevel(data.get("intent_level", "low")),
                draft_email=data.get("draft_email")
            )
        except json.JSONDecodeError:
            return self._error_result("JSON parse error")

    def _error_result(self, error: str) -> GeminiAnalysisResult:
        return GeminiAnalysisResult(
            score=0,
            reasoning=f"Analysis failed: {error}",
            intent_level=IntentLevel.LOW,
            draft_email=None
        )
