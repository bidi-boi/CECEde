import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import MarketingHomePage from "./page";

describe("MarketingHomePage", () => {
  it("renders the placeholder heading", () => {
    render(<MarketingHomePage />);
    expect(screen.getByRole("heading", { name: /CECEde/i })).toBeInTheDocument();
  });
});
