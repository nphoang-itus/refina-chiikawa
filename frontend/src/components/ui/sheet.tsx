import { useEffect, useRef, type ReactNode } from "react";

/** An in-page modal panel (native `<dialog>`), never a browser alert/confirm. */
export function Sheet({
  open,
  title,
  onClose,
  children,
}: {
  open: boolean;
  title: string;
  onClose: () => void;
  children: ReactNode;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const dialog = ref.current;
    if (!dialog) return;
    if (open && !dialog.open) dialog.showModal();
    if (!open && dialog.open) dialog.close();
  }, [open]);
  return (
    <dialog
      ref={ref}
      onClose={() => open && onClose()}
      aria-labelledby="sheet-title"
      className="mx-auto mt-auto mb-0 w-full max-w-lg rounded-t-xl bg-background p-5 text-foreground backdrop:bg-black/40 sm:my-auto sm:rounded-xl"
    >
      <h2 id="sheet-title" className="mb-3 text-lg font-semibold">
        {title}
      </h2>
      {children}
    </dialog>
  );
}
