# Compliance checklist — pagos y PII (humano)

**No es parte del contrato mecánico** (`stack_contract`, CI). Completar cuando el epic procese pagos, datos personales o secretos.

Marcar `[x]` cuando esté revisado. Firmas = responsabilidad del equipo, no del agente.

---

## Pagos (Stripe, PayPal, etc.)

- [ ] Alcance PCI definido (SAQ A vs servidor que toca PAN)
- [ ] Claves API solo en variables de entorno / vault; nunca en repo
- [ ] Webhooks con verificación de firma (`Stripe-Signature`, etc.)
- [ ] Idempotencia en cobros y reembolsos documentada
- [ ] Logs sin números de tarjeta ni CVV

**Product owner:** _________________ **Fecha:** _________

---

## Datos personales (PII / GDPR-style)

- [ ] Inventario de qué PII se almacena y por cuánto tiempo
- [ ] Base legal / consentimiento documentada si aplica
- [ ] Export y borrado de usuario posibles o planificados
- [ ] Cifrado en tránsito (HTTPS) y en reposo (DB, backups)
- [ ] Acceso mínimo (roles, sin PII en analytics sin anonimizar)

**Tech lead:** _________________ **Fecha:** _________

---

## Secretos y terceros

- [ ] `.env` / credenciales en `.gitignore`; plantilla `.env.example` sin valores reales
- [ ] Rotación de claves tras incidente o offboarding
- [ ] DPA / términos con proveedores (OpenRouter, email, etc.) revisados si hay PII

---

## Relación con stack-governance

| Automatizado (CI) | Este checklist |
|-------------------|----------------|
| Versiones de SDK de pago en `approved-pins` | Política de negocio y legal |
| `stack_contract` bloquea deps no aprobadas | Retención y derechos del titular |
| Context7 valida API del SDK | Quién puede ver datos en producción |

Cuando el epic **no** toca pagos ni PII, omitir este archivo o marcar N/A.
