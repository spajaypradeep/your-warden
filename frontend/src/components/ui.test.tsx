import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { EmptyState, ErrorState, StatusBadge } from "./ui";
import { ApiError } from "../api/client";

describe("evidence feedback components", () => {
  it("renders semantic status text instead of colour alone", () => {
    render(<><StatusBadge status="PASS"/><StatusBadge status="UNVERIFIED"/><StatusBadge status="DENY"/></>);
    expect(screen.getByText("PASS")).toBeVisible();
    expect(screen.getByText("UNVERIFIED")).toBeVisible();
    expect(screen.getByText("DENY")).toBeVisible();
  });

  it("renders a meaningful empty state action", () => {
    render(<EmptyState title="No reports" detail="Generate a report first." action={<button>Run verification</button>}/>);
    expect(screen.getByRole("heading", { name: "No reports" })).toBeVisible();
    expect(screen.getByRole("button", { name: "Run verification" })).toBeEnabled();
  });

  it("shows a sanitised API request reference", () => {
    render(<ErrorState error={new ApiError(403, "Reviewer authentication is required.", "req_test")}/>);
    expect(screen.getByRole("alert")).toHaveTextContent("Reviewer authentication is required.");
    expect(screen.getByText("Request: req_test")).toBeVisible();
  });
});
