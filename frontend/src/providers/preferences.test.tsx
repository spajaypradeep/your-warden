import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { PreferencesProvider, usePreferences } from "./preferences";

function Probe() {
  const preferences = usePreferences();
  return <><span>{preferences.theme}</span><button onClick={() => preferences.setTheme("light")}>Light</button><button onClick={() => preferences.setCollapsed(true)}>Collapse</button></>;
}

describe("dashboard preferences", () => {
  it("persists non-sensitive theme and layout preferences only", async () => {
    localStorage.clear();
    const view = render(<PreferencesProvider><Probe/></PreferencesProvider>);
    await view.findByText("dark");
    fireEvent.click(screen.getByRole("button", { name: "Light" }));
    fireEvent.click(screen.getByRole("button", { name: "Collapse" }));
    expect(document.documentElement.dataset.theme).toBe("light");
    expect(JSON.parse(localStorage.getItem("your-warden-dashboard-preferences") ?? "{}")).toMatchObject({ theme: "light", collapsed: true });
  });
});
