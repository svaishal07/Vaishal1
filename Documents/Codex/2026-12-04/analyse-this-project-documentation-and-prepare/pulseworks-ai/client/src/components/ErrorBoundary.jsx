import { Component } from 'react';

export default class ErrorBoundary extends Component {
  constructor(props) { super(props); this.state = { error: null }; }
  static getDerivedStateFromError(error) { return { error }; }
  componentDidCatch(error) { console.error('PulseWorks rendering error:', error); }
  render() {
    if (!this.state.error) return this.props.children;
    return <main className="recovery"><p className="eyebrow">Something went wrong</p><h1>This page could not load</h1><p>Return to the task list and try again. Your saved tasks are safe.</p><a className="button" href="/tasks">Return to tasks</a><button className="plain-button" onClick={() => window.location.reload()}>Reload page</button></main>;
  }
}
