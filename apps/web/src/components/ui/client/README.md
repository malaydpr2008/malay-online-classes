# Interactive kit pieces (ADR-0015)

Reserved for components that need a library such as Radix. None exist yet: the kit uses native `<dialog>` and
`popover` first (slice 016a research R2).

Files here are client islands. They are imported only by route-local client code, never by `src/blocks/**` or
`src/components/shell/**` (ESLint). Record each one's byte cost on its route in the slice's `validation.md`.
