import { Home } from "@/screens/Home";
import { Check } from "@/screens/Check";
import { Practice } from "@/screens/Practice";
import { Path } from "@/screens/Path";
import { Lesson } from "@/screens/Lesson";
import { EventScreen } from "@/screens/Event";
import { ReportScreen } from "@/screens/Report";
import { useRoute, type Route } from "@/lib/router";

export function Screen({ route }: { route: Route }) {
  switch (route.name) {
    case "home":
      return <Home section={route.section} />;
    case "path":
      return <Path signinFailed={route.signinFailed} />;
    case "practice":
      return <Practice key={route.id} id={route.id} />;
    case "lesson":
      return <Lesson key={route.id} id={route.id} />;
    case "event":
      return <EventScreen key={route.id} id={route.id} />;
    case "check":
      return <Check />;
    case "report":
      return <ReportScreen key={route.id} id={route.id} />;
  }
}

export function App() {
  return <Screen route={useRoute()} />;
}
