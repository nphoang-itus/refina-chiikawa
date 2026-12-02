import { Home } from "@/screens/Home";
import { Check } from "@/screens/Check";
import { Practice } from "@/screens/Practice";
import { ReportScreen } from "@/screens/Report";
import { useRoute, type Route } from "@/lib/router";

export function Screen({ route }: { route: Route }) {
  switch (route.name) {
    case "home":
      return <Home section={route.section} />;
    case "practice":
      return <Practice key={route.id ?? "list"} id={route.id} />;
    case "check":
      return <Check />;
    case "report":
      return <ReportScreen key={route.id} id={route.id} />;
  }
}

export function App() {
  return <Screen route={useRoute()} />;
}
