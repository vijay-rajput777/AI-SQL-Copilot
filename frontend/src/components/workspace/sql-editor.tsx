"use client";

import Editor from "@monaco-editor/react";
import { useTheme } from "next-themes";

export function SqlEditor({
  value,
  onChange,
  onRun,
}: {
  value: string;
  onChange: (v: string) => void;
  onRun: () => void;
}) {
  const { resolvedTheme } = useTheme();
  return (
    <div className="h-64 overflow-hidden rounded-md border border-border">
      <Editor
        language="sql"
        theme={resolvedTheme === "light" ? "light" : "vs-dark"}
        value={value}
        onChange={(v) => onChange(v ?? "")}
        loading={<p className="p-3 text-sm text-muted-foreground">Loading editor…</p>}
        onMount={(editor, monaco) => {
          editor.addCommand(monaco.KeyMod.CtrlCmd | monaco.KeyCode.Enter, onRun);
        }}
        options={{ minimap: { enabled: false }, fontSize: 14, wordWrap: "on", scrollBeyondLastLine: false, automaticLayout: true }}
      />
    </div>
  );
}
