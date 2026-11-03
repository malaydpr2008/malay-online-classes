export const READER_SIZES = ["sm", "md", "lg"] as const;
export type ReaderSize = (typeof READER_SIZES)[number];
export const READER_SIZE_KEY = "moc-reader-size";

/** Applies the stored reader text size before first paint (no layout shift); inline in the reader page. */
export function readerSizeScript(elementId: string): string {
  const id = JSON.stringify(elementId);
  const key = JSON.stringify(READER_SIZE_KEY);
  return `(function(){try{var s=localStorage.getItem(${key});var e=document.getElementById(${id});if(e&&(s==="sm"||s==="lg"))e.dataset.readerSize=s}catch(_){}})()`;
}
