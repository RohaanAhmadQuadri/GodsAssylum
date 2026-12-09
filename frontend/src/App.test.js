import { render, screen } from '@testing-library/react';
import Logo from './components/Logo';
import LoadingSpinner from './components/LoadingSpinner';

test('renders God\'s Assylum brand logo SVG', () => {
  const { container } = render(<Logo />);
  expect(container.querySelector('svg.logo-emblem')).toBeInTheDocument();
});

test('renders loading spinner with label', () => {
  render(<LoadingSpinner text="Initializing Sanctuary..." />);
  expect(screen.getByText(/Initializing Sanctuary.../i)).toBeInTheDocument();
});
