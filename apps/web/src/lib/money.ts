// Money is integer paise in every API (CLAUDE.md). Shown with Indian grouping and Latin digits in
// both languages, like the rest of the site: ₹1,00,000.
const RUPEES = new Intl.NumberFormat("en-IN", {
  style: "currency",
  currency: "INR",
  maximumFractionDigits: 0,
});

export function formatRupees(rupees: number): string {
  return RUPEES.format(rupees);
}

export function formatPaise(paise: number): string {
  return RUPEES.format(Math.floor(paise / 100));
}
