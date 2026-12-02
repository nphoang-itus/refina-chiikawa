import copy from "@/copy/vi.json";

export function App() {
  return (
    <main className="p-6">
      <h1 className="text-2xl font-semibold">{copy.home.title}</h1>
    </main>
  );
}
