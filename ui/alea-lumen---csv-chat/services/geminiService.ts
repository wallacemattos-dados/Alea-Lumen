
import { GoogleGenAI } from "@google/genai";
import { Message } from "../types";

export const callGemini = async (
  userMessage: string,
  history: Message[],
  systemPrompt: string,
  csvContext: string
): Promise<string> => {
  const apiKey = process.env.API_KEY;
  if (!apiKey) {
    throw new Error("API Key not found");
  }

  const ai = new GoogleGenAI({ apiKey });
  
  const fullSystemInstruction = `
    ${systemPrompt}
    
    Abaixo está o contexto de dados de um arquivo CSV que o usuário enviou:
    ---
    ${csvContext}
    ---
    Por favor, utilize os dados acima para responder de forma precisa. 
    Se a pergunta não for relacionada aos dados, responda normalmente.
  `;

  // Filter history to Gemini format (excluding the current user message being sent)
  const chatHistory = history.map(msg => ({
    role: msg.role === 'user' ? 'user' : 'model',
    parts: [{ text: msg.content }]
  }));

  try {
    const response = await ai.models.generateContent({
      model: "gemini-3-flash-preview",
      contents: [
        ...chatHistory,
        { role: 'user', parts: [{ text: userMessage }] }
      ],
      config: {
        systemInstruction: fullSystemInstruction,
        temperature: 0.7,
      },
    });

    return response.text || "Desculpe, não consegui gerar uma resposta.";
  } catch (error) {
    console.error("Gemini API Error:", error);
    throw error;
  }
};
