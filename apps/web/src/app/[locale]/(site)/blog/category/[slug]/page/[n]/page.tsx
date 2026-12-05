import { filterRoute } from "@/components/blog/filter-routes";

const route = filterRoute("category");

export const revalidate = 300;
export const dynamicParams = true;

export function generateStaticParams() {
  return [];
}

export const generateMetadata = route.metadata;
export default route.Page;
