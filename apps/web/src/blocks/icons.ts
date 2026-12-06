import type { Schemas } from "@moc/api-client";
import {
  ArrowRight,
  Award,
  BookOpen,
  Calendar,
  Calculator,
  CircleCheck,
  Clock,
  Download,
  ExternalLink,
  Globe,
  GraduationCap,
  Heart,
  HeartHandshake,
  Languages,
  Laptop,
  LayoutList,
  Lightbulb,
  type LucideIcon,
  Mail,
  MapPin,
  MessageCircle,
  Pencil,
  Phone,
  Play,
  Rocket,
  ShieldCheck,
  Sparkles,
  Star,
  Target,
  Trophy,
  Users,
  Video,
} from "lucide-react";

/** The curated icon set editors pick from (keep in sync with cms/blocks/feature_grid.py FEATURE_ICONS). */
export const FEATURE_ICONS: Record<string, LucideIcon> = {
  award: Award,
  "book-open": BookOpen,
  calculator: Calculator,
  "circle-check": CircleCheck,
  clock: Clock,
  globe: Globe,
  "graduation-cap": GraduationCap,
  "heart-handshake": HeartHandshake,
  languages: Languages,
  laptop: Laptop,
  "layout-list": LayoutList,
  lightbulb: Lightbulb,
  "map-pin": MapPin,
  "message-circle": MessageCircle,
  pencil: Pencil,
  phone: Phone,
  rocket: Rocket,
  "shield-check": ShieldCheck,
  sparkles: Sparkles,
  star: Star,
  target: Target,
  trophy: Trophy,
  users: Users,
  video: Video,
};

type ButtonIcon = NonNullable<Schemas["Cta"]["icon"]>;

/** Button icons editors pick from (slice 018a; keep in sync with cms/blocks/common.py BUTTON_ICONS). */
export const BUTTON_ICONS: Record<ButtonIcon, LucideIcon> = {
  "arrow-right": ArrowRight,
  "external-link": ExternalLink,
  download: Download,
  play: Play,
  whatsapp: MessageCircle,
  phone: Phone,
  mail: Mail,
  "map-pin": MapPin,
  calendar: Calendar,
  heart: Heart,
  "book-open": BookOpen,
};

/** Icons that point onwards sit after the label; the others before it. */
export const TRAILING_ICONS: ReadonlySet<ButtonIcon> = new Set(["arrow-right", "external-link"]);
