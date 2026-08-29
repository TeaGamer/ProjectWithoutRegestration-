"use client";
import { useState, KeyboardEvent, useRef, useEffect } from "react";

interface ChatInputProps {
  onSend: (text: string) => void;
  disabled: boolean;
}

export default function ChatInput({ onSend, disabled }: ChatInputProps) {
  const [value, setValue] = useState("");
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  // Auto-resize textarea
  useEffect(() => {
    const el = textareaRef.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, 120)}px`;
  }, [value]);

  const handleSend = () => {
    if (value.trim() && !disabled) {
      onSend(value.trim());
      setValue("");
    }
  };

  const handleKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const canSend = !!value.trim() && !disabled;

  return (
    <div
      style={{
        padding: "0.75rem 1rem",
        background: "var(--surface)",
        borderTop: "1px solid var(--border)",
        display: "flex",
        gap: "0.5rem",
        alignItems: "flex-end",
        flexShrink: 0,
      }}
    >
      <textarea
        ref={textareaRef}
        value={value}
        onChange={(e) => setValue(e.target.value)}
        onKeyDown={handleKeyDown}
        disabled={disabled}
        placeholder="Zadaj pytanie o program studiów… (Enter = wyślij, Shift+Enter = nowa linia)"
        rows={1}
        style={{
          flex: 1,
          padding: "0.625rem 0.875rem",
          borderRadius: "1.5rem",
          border: "1.5px solid var(--border)",
          resize: "none",
          fontSize: "0.9rem",
          fontFamily: "inherit",
          lineHeight: 1.5,
          overflowY: "auto",
          background: disabled ? "#f1f5f9" : "white",
          color: "var(--text)",
          transition: "border-color 0.2s",
        }}
        onFocus={(e) => (e.target.style.borderColor = "var(--primary)")}
        onBlur={(e) => (e.target.style.borderColor = "var(--border)")}
      />
      <button
        onClick={handleSend}
        disabled={!canSend}
        aria-label="Wyślij wiadomość"
        style={{
          width: 40,
          height: 40,
          borderRadius: "50%",
          background: canSend ? "var(--primary)" : "var(--border)",
          border: "none",
          cursor: canSend ? "pointer" : "not-allowed",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          flexShrink: 0,
          transition: "background 0.2s",
        }}
        onMouseEnter={(e) => {
          if (canSend)
            (e.currentTarget as HTMLButtonElement).style.background =
              "var(--primary-hover)";
        }}
        onMouseLeave={(e) => {
          if (canSend)
            (e.currentTarget as HTMLButtonElement).style.background =
              "var(--primary)";
        }}
      >
        <svg
          width="17"
          height="17"
          viewBox="0 0 24 24"
          fill="none"
          stroke={canSend ? "white" : "#94a3b8"}
          strokeWidth="2.5"
          strokeLinecap="round"
          strokeLinejoin="round"
        >
          <line x1="22" y1="2" x2="11" y2="13" />
          <polygon points="22 2 15 22 11 13 2 9 22 2" />
        </svg>
      </button>
    </div>
  );
}
