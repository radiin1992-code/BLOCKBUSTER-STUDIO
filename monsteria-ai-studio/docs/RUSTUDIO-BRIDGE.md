# RuStudio bridge contract

Direct Studio transfer is not implemented until a companion bridge exists. Proposed flow:
1. User opens bridge in the connected RuStudio session.
2. Bridge issues a short-lived one-time pairing code.
3. User pairs from Monsteria; backend exchanges code for a scoped token.
4. Monsteria sends asset bytes plus manifest.
5. Bridge validates file type and size, previews import, and asks for explicit confirmation.
6. Bridge imports into Workspace.MonsteriaImports and returns created instance paths.
7. App records transfer status and requests a verification snapshot.

Endpoints to implement in the companion: POST /pair/start, POST /pair/confirm, POST /assets/import; GET /transfers/{id}; POST /transfers/{id}/verify. Never log pairing tokens or modify unrelated place objects.
