import { createNavigation } from "next-intl/navigation";
import { routing } from "./routing";

// Locale-aware wrappers: hrefs are written without a locale prefix ("/courses").
export const { Link, redirect, usePathname, useRouter, getPathname } = createNavigation(routing);
