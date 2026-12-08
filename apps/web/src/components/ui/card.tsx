import { cn } from "@/lib/utils";

export function Card({ className, ...props }: React.ComponentProps<"section">) {
  return <section className={cn("rounded-xl border border-border bg-card text-card-foreground shadow-[0_2px_8px_0_rgba(16,35,65,0.02)]", className)} {...props} />;
}
export function CardHeader({ className, ...props }: React.ComponentProps<"div">) { return <div className={cn("px-6 pt-6 pb-3", className)} {...props} />; }
export function CardTitle({ className, ...props }: React.ComponentProps<"h2">) { return <h2 className={cn("text-base font-semibold tracking-tight", className)} {...props} />; }
export function CardDescription({ className, ...props }: React.ComponentProps<"p">) { return <p className={cn("mt-1 text-sm text-muted-foreground leading-relaxed", className)} {...props} />; }
export function CardContent({ className, ...props }: React.ComponentProps<"div">) { return <div className={cn("px-6 pb-6", className)} {...props} />; }
