/**
 * Every other route renders nothing in the search slot. Without this, a client navigation away from the
 * dialog (choosing a result) would keep the slot's last content, i.e. the dialog (Next keeps a parallel
 * slot's state on soft navigation; `default.tsx` only covers full page loads).
 */
export default function NoSearchDialog() {
  return null;
}
