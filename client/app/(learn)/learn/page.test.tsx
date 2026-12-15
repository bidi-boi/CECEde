import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import LearnIndexPage from "./page";

describe("LearnIndexPage", () => {
  it("renders the placeholder heading and the sample article", () => {
    render(<LearnIndexPage />);
    expect(screen.getByRole("heading", { name: /Learn/i })).toBeInTheDocument();
    expect(screen.getByText(/Welcome to CECEde/i)).toBeInTheDocument();
  });
});
