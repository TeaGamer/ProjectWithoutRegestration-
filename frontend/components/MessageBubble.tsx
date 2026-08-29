interface Source {
  content: string;
  source: string;
  page?: number;
}

interface MessageProps {
  message: {
    id: string;
    role: "user" | "assistant";
    content: string;
    sources?: Source[];
  };
}

export default function MessageBubble({ message }: MessageProps) {
  const isUser = message.role === "user";

  return (
    <div
      style={{
        display: "flex",
        justifyContent: isUser ? "flex-end" : "flex-start",
        gap: "0.5rem",
        alignItems: "flex-start",
      }}
    >
      {!isUser && (
        <div
          style={{
            width: 32,
            height: 32,
            borderRadius: "50%",
            background: "var(--primary)",
            color: "white",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            fontSize: "0.7rem",
            fontWeight: 700,
            flexShrink: 0,
            marginTop: 2,
          }}
        >
          AI
        </div>
      )}

      <div style={{ maxWidth: "75%" }}>
        <div
          style={{
            padding: "0.625rem 0.875rem",
            borderRadius: isUser
              ? "1rem 1rem 0.25rem 1rem"
              : "1rem 1rem 1rem 0.25rem",
            background: isUser ? "var(--primary)" : "var(--surface)",
            color: isUser ? "white" : "var(--text)",
            border: isUser ? "none" : "1px solid var(--border)",
            fontSize: "0.9rem",
            lineHeight: 1.65,
            whiteSpace: "pre-wrap",
            wordBreak: "break-word",
          }}
        >
          {message.content}
        </div>

        {message.sources && message.sources.length > 0 && (
          <details style={{ marginTop: "0.375rem" }}>
            <summary
              style={{
                fontSize: "0.75rem",
                color: "var(--text-muted)",
                cursor: "pointer",
                padding: "0.2rem 0",
              }}
            >
              ▶ Źródła ({message.sources.length})
            </summary>
            <div
              style={{
                display: "flex",
                flexDirection: "column",
                gap: "0.25rem",
                marginTop: "0.25rem",
              }}
            >
              {message.sources.map((src, i) => (
                <div
                  key={i}
                  style={{
                    padding: "0.5rem 0.75rem",
                    background: "#f8fafc",
                    border: "1px solid var(--border)",
                    borderRadius: "0.5rem",
                    fontSize: "0.75rem",
                    color: "#475569",
                  }}
                >
                  <strong>
                    {src.source}
                    {src.page != null ? `, str. ${src.page}` : ""}
                  </strong>
                  <p style={{ marginTop: "0.2rem", opacity: 0.8 }}>
                    {src.content}
                  </p>
                </div>
              ))}
            </div>
          </details>
        )}
      </div>
    </div>
  );
}
