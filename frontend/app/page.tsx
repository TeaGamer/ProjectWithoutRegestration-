"use client";
import Chat from "@/components/Chat";

export default function Home() {
  return (
    <main style={{ height: "100vh", display: "flex", flexDirection: "column" }}>
      <header
        style={{
          background: "var(--primary)",
          color: "white",
          padding: "0.875rem 1.5rem",
          boxShadow: "0 2px 8px rgba(0,0,0,0.15)",
          flexShrink: 0,
        }}
      >
        <h1 style={{ fontSize: "1.125rem", fontWeight: 700 }}>
          Chatbot Programu Studiów
        </h1>
        <p style={{ fontSize: "0.8rem", opacity: 0.85, marginTop: "0.125rem" }}>
          Asystent akademicki · LLM + RAG
        </p>
      </header>
      <Chat />
    </main>
  );
}
