// React 19 still requires class components for error boundaries — there is
// no hook equivalent for `componentDidCatch` / `getDerivedStateFromError`.

import { Component } from 'react'
import type { ErrorInfo, ReactNode } from 'react'

type Props = { children: ReactNode }
type State = { hasError: boolean }

export class ErrorBoundary extends Component<Props, State> {
  state: State = { hasError: false }

  static getDerivedStateFromError(): State {
    return { hasError: true }
  }

  componentDidCatch(error: Error, info: ErrorInfo): void {
    // Render-tree exception. Console only — no telemetry per NFR-S5.
    console.error('ErrorBoundary caught:', error, info.componentStack)
  }

  render(): ReactNode {
    if (this.state.hasError) {
      return (
        <div role="alert" className="error-boundary">
          Something went wrong. Refresh the page.
        </div>
      )
    }
    return this.props.children
  }
}
