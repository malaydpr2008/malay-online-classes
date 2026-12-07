/**
 * What the "Latest articles" list of a blog list page holds. On page 1 of `/blog` the featured
 * article (the one ticked Featured, or the newest) is shown above the list and left out of it, so a
 * blog whose only article is featured has nothing left to list: the section is then hidden, never
 * an empty state under the article it claims is missing.
 */
export function latestList<Card extends { key: string }>({
  home,
  featured,
  results,
}: {
  home: boolean;
  featured: Card | null;
  results: Card[];
}): { cards: Card[]; show: boolean; emptyBack: boolean } {
  const cards = featured ? results.filter((card) => card.key !== featured.key) : results;
  return {
    cards,
    show: cards.length > 0 || !featured,
    // the empty state's "Back to the blog" would link the blog's front page to itself
    emptyBack: !home,
  };
}
