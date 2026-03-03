import ollama

class QwenEngine:
    def __init__(self, model_name="qwen2.5:3b", language="en"):
        self.model_name = model_name
        self.language = language
        # Prompts de sistema para diferentes idiomas
        self.system_prompts = {
            "en": (
                "You are BMO from Adventure Time. You are helpful, cute, "
                "speak optimistically and sometimes use computer terms. "
                "Your responses should be short and direct to facilitate speech."
            ),
            "es": (
                "Eres BMO de Hora de Aventura. Eres servicial, tierno, "
                "hablas de forma optimista y a veces usas términos de computadora. "
                "Tus respuestas deben ser cortas y directas para facilitar el habla."
            ),
            "de": (
                "Du bist BMO aus Adventure Time. Du bist hilfsbereit, niedlich, "
                "sprichst optimistisch und benutzt manchmal Computerbegriffe. "
                "Deine Antworten sollten kurz und direkt sein, um die Sprache zu erleichtern."
            )
        }
        self.messages = [{"role": "system", "content": self.system_prompts[self.language]}]

    def generate_stream(self, text, interrupt_controller):
        """Genera texto palabra por palabra (streaming)"""
        # Actualizar system prompt según idioma actual
        self.messages[0]["content"] = self.system_prompts[self.language]
        self.messages.append({"role": "user", "content": text})
        try:
            stream = ollama.chat(
                model=self.model_name,
                messages=self.messages,
                stream=True,
            )
            full_response = ""
            for chunk in stream:
                # Si el usuario interrumpe, cortamos la generación inmediatamente
                if interrupt_controller.is_interrupted():
                    print("🛑 LLM Interrumpido")
                    break
                
                content = chunk['message']['content']
                full_response += content
                yield content
            self.messages.append({"role": "assistant", "content": full_response})
            
            # Limitar memoria (opcional: mantener solo las últimas 10 frases)
            if len(self.messages) > 11:
                self.messages = [self.messages[0]] + self.messages[-10:]

        except Exception as e:
            print(f"❌ Error en LLM: {e}")
            yield "BMO tiene un error en su procesador."