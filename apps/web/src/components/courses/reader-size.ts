// The lesson reader's text size: stored in localStorage and applied to <html data-reader-size> before
// first paint by the shell script (enhance-script.ts); CSS scales `.reader-body` from it.
export const READER_SIZES = ["sm", "md", "lg"] as const;
export type ReaderSize = (typeof READER_SIZES)[number];
export const READER_SIZE_KEY = "moc-reader-size";
