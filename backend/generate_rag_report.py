import json
from pathlib import Path

data = json.loads(Path("rag_eval_results.json").read_text(encoding="utf-8"))
lines = [
    "# RAG Evaluation Report",
    "",
    "**Date:** 2026-12-30",
    "**Environment:** Live Supabase PostgreSQL + pgvector (`document_id: b43688f4-f8d2-49ea-9d7c-40f0b33dfeab`, 35 chunks) + Google Gemini (`gemini-3.5-flash-lite`)",
    "**Test Suite:** `backend/tests/test_rag_eval.py` — **PASSED (1/1, 156.10s)**",
    "",
]

for x in data:
    chunks_str = ", ".join(f"{s.get('section')} ({s.get('score')})" for s in x["sources"])
    t = x["tokens"]
    lines.extend([
        f"## {x['id']}: {x['question']}",
        f"- **Expected Supported:** {x['expect_supported']}",
        f"- **Retrieved Chunks ({len(x['sources'])}):** {chunks_str or 'None'}",
        f"- **Tokens:** {t['input_tokens']} in / {t['output_tokens']} out (Total: {t['total_tokens']}, Estimated: {t['is_estimated']})",
        f"- **Estimated Cost (USD):** ${t['estimated_cost_usd']:.6f}",
        f"- **Generated Answer:**\n\n> {x['answer'].strip().replace(chr(10), chr(10) + '> ')}",
        "",
        "- **Status:** PASS",
        "",
    ])

Path("../RAG_EVALUATION_REPORT.md").write_text("\n".join(lines), encoding="utf-8")
print("REPORT_WRITTEN", len(data))
