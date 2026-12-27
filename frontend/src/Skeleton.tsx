// Adapted from shadcn/ui, new-york-v4/skeleton (MIT).
export function Skeleton({
  className = "",
  ...props
}: React.ComponentProps<"div">) {
  return (
    <div
      data-slot="skeleton"
      className={"animate-pulse rounded-md bg-slate-800 p-5 " + className}
      {...props}
    />
  );
}
