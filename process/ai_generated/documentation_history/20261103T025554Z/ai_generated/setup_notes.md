# Setup notes — AI-authored

## Why AGENTS.md

Codex reads AGENTS.md for persistent project instructions when starting work. Keep it short, specific, and actionable: purpose, working boundaries, key context paths, and later verified run/test commands. Store full discussions in notes, not in the instruction file. Update it when the student changes the working agreement or the project acquires concrete build instructions.

The professor's instructions say AGENT.md; Codex's default recognized filename is AGENTS.md. We use AGENTS.md rather than an unrecognized singular duplicate. Opening the dedicated folder as the workspace makes the project instructions easy to discover. A later fresh session should verify the active instruction sources rather than assume the current parent-root session loaded this new nested file automatically.

Official setup reference (consulted 2026-11-02): [Custom instructions with AGENTS.md](https://learn.chatgpt.com/docs/agent-configuration/agents-md). Only agent-setup documentation was consulted; no research into the project domain or implementation has begun.

## Structure rationale

human_inputs/ contains exact student directions. ai_generated/ contains generated notes and future outputs. reference_materials/ contains frozen mixed-provenance prior materials; it is not labeled as purely human work. The root description and AGENTS.md remain discoverable and explicitly disclose AI authorship. No empty application skeleton or technology choices were introduced.

Review the concrete AGENTS.md with the student before advancing. All substantive instructions were drawn from existing directions; unresolved product/technical decisions remain open for the later interview.
