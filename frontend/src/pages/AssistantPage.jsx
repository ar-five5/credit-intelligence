import { useState } from "react";
import client from "../api/client.js";

//creditworthiness-eval
export default function AssistantPage() {
  const [question, setQuestion] = useState("");
  const [turns, setTurns] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(event) {
    event.preventDefault();
    if (!question.trim()) return;
    setError("");
    setLoading(true);
    const askedQuestion = question;
    try {
      const { data } = await client.post("/assistant/query", { question: askedQuestion });
      setTurns((prev) => [...prev, { question: askedQuestion, ...data }]);
      setQuestion("");
    } catch (err) {
      setError(err?.response?.data?.detail || "Assistant request failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div>
      <div className="page-header">
        <h1>Credit Policy Assistant</h1>
      </div>
      <p className="page-subtitle">
        Ask about lending policy in plain language. Answers are grounded in the synthetic policy
        corpus only and never issue a lending decision — this is isolated from the risk scoring
        model.
      </p>

      <div className="card">
        <div className="chat-log">
          {turns.length === 0 && (
            <p className="muted">
              Try: "What risk score range gets auto-approved?" or "How long are audit records
              kept?"
            </p>
          )}
          {turns.map((turn, i) => (
            <div key={i} className="chat-turn">
              <div className="chat-question">{turn.question}</div>
              <div className="chat-answer">{turn.answer}</div>
              {turn.sources.length > 0 && (
                <div className="chat-sources">
                  Sources: {turn.sources.map((s) => `${s.title} (${s.similarity.toFixed(2)})`).join(", ")}
                </div>
              )}
            </div>
          ))}
        </div>

        {error && <p className="error-text">{error}</p>}

        <form className="chat-input-row" onSubmit={handleSubmit}>
          <input
            placeholder="Ask about lending policy..."
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
          />
          <button type="submit" disabled={loading}>
            {loading ? "Asking..." : "Ask"}
          </button>
        </form>
      </div>
    </div>
  );
}
