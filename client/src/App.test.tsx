import { render, screen } from '@testing-library/react'
import { describe, it, expect, vi } from 'vitest'
import App from './App'

// Mock axios to prevent network calls during tests
vi.mock('axios', () => ({
  default: {
    get: vi.fn(() => Promise.resolve({ data: { status: 'Mock Active' } })),
  },
}))

describe('App', () => {
  it('renders the dashboard title', async () => {
    render(<App />)
    const titleElement = await screen.findByText(/CECEde Dashboard/i)
    expect(titleElement).toBeInTheDocument()
  })

  it('renders the upload button', async () => {
    render(<App />)
    const buttonElement = await screen.findByText(/Upload File/i)
    expect(buttonElement).toBeInTheDocument()
  })
})
