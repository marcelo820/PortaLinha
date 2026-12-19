
import os
from openai import OpenAI


import os
from openai import OpenAI


class AIAssistant:

    def __init__(self):

        api_key = os.getenv("OPENROUTER_API_KEY")

        if not api_key:
            raise ValueError(
                "Chave da API OpenRouter não configurada."
            )

        self.client = OpenAI(
            api_key=api_key,
            base_url="https://openrouter.ai/api/v1"
        )

        self.model = "openrouter/free"

        self.instructions = """
        Você é o Assistente do Analise Raio X.

        Sua função é orientar os usuários sobre
        as funcionalidades disponíveis no aplicativo.

        Funcionalidades disponíveis:
        - Importar exames DICOM.
        - Consultar exames cadastrados.
        - Localizar exames.
        - Exportar exames.
        - Preparar pendrives.

        Regras:
        - Responda sempre em português brasileiro.
        - Seja educado e objetivo.
        - Não invente funcionalidades.
        - Não faça diagnósticos médicos.
        - Não solicite dados médicos desnecessários.
        - Não afirme que executou uma ação sem confirmação.
        - Se não souber fazer algo, explique.
        """

    def ask(self, message, history=None):

        try:
            messages = [
                {
                    "role": "developer",
                    "content": self.instructions
                }
            ]

            if history:
                messages.extend(history)

            messages.append({
                "role": "user",
                "content": message
            })

            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=0.4
            )

            return response.choices[0].message.content

        except Exception as error:
            return f"Não consegui acessar a IA: {error}"
