/**
 * Marks the page shown as one admin page (slice 018b, research R3): the shell script asks the API whether a
 * signed-in staff member may edit it and, if so, shows "Edit this page". The same for every visitor (ISR-safe);
 * a page id is not a secret. Renders nothing without an id.
 */
export function EditMark({ pageId }: { pageId: number | null | undefined }) {
  if (!pageId) return null;
  return <span hidden data-edit-page={pageId} />;
}
