/**
 * GOD'S ASSYLUM — Emblem & Logo Component
 * Futuristic, mysterious sacred-cybernetic crest.
 */
import React from 'react';

export default function Logo({ size = 40, className = '', glow = true }) {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      viewBox="0 0 100 100"
      width={size}
      height={size}
      className={`logo-emblem ${className}`}
      style={{
        display: 'inline-block',
        verticalAlign: 'middle',
        flexShrink: 0,
        filter: glow ? 'drop-shadow(0 0 12px rgba(59, 130, 246, 0.45))' : 'none',
      }}
    >
      <defs>
        {/* Dark Obsidian Hexagon Gradient */}
        <linearGradient id="logoBgGrad" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stopColor="#0e0e1a" />
          <stop offset="50%" stopColor="#141428" />
          <stop offset="100%" stopColor="#080810" />
        </linearGradient>

        {/* Electric Cyber Gradient */}
        <linearGradient id="logoCyberGrad" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stopColor="#06b6d4" />
          <stop offset="50%" stopColor="#3b82f6" />
          <stop offset="100%" stopColor="#8b5cf6" />
        </linearGradient>

        {/* Core Apex Gradient */}
        <linearGradient id="logoCoreGrad" x1="0%" y1="100%" x2="100%" y2="0%">
          <stop offset="0%" stopColor="#8b5cf6" />
          <stop offset="50%" stopColor="#3b82f6" />
          <stop offset="100%" stopColor="#06b6d4" />
        </linearGradient>

        {/* Glow filter */}
        <filter id="logoGlowFilter" x="-20%" y="-20%" width="140%" height="140%">
          <feGaussianBlur stdDeviation="2" result="blur" />
          <feMerge>
            <feMergeNode in="blur" />
            <feMergeNode in="SourceGraphic" />
          </feMerge>
        </filter>
      </defs>

      {/* Outer Cybernetic Hexagon */}
      <polygon
        points="50,4 90,26 90,74 50,96 10,74 10,26"
        fill="url(#logoBgGrad)"
        stroke="url(#logoCyberGrad)"
        strokeWidth="2.5"
      />

      {/* Tech Reticle Circle */}
      <circle
        cx="50"
        cy="50"
        r="36"
        fill="none"
        stroke="rgba(59, 130, 246, 0.25)"
        strokeWidth="1.2"
        strokeDasharray="6 3 2 3"
      />

      {/* Hexagon Node Dots */}
      <circle cx="50" cy="4" r="2.2" fill="#06b6d4" />
      <circle cx="90" cy="26" r="2.2" fill="#3b82f6" />
      <circle cx="90" cy="74" r="2.2" fill="#8b5cf6" />
      <circle cx="50" cy="96" r="2.2" fill="#8b5cf6" />
      <circle cx="10" cy="74" r="2.2" fill="#3b82f6" />
      <circle cx="10" cy="26" r="2.2" fill="#06b6d4" />

      {/* Inner Asylum Core Geometry */}
      <g filter="url(#logoGlowFilter)">
        {/* Inner Concentric Ring */}
        <circle
          cx="50"
          cy="50"
          r="24"
          fill="none"
          stroke="url(#logoCyberGrad)"
          strokeWidth="2"
          strokeDasharray="24 6 12 6"
        />

        {/* Sovereign Triangular Crown */}
        <path d="M50 20 L68 62 L50 54 L32 62 Z" fill="url(#logoCoreGrad)" opacity="0.92" />

        {/* Center All-Seeing Diamond & Aperture */}
        <polygon points="50,38 58,50 50,62 42,50" fill="#06b6d4" />
        <circle cx="50" cy="50" r="3.5" fill="#ffffff" />

        {/* Cybernetic Crosshairs */}
        <line x1="50" y1="12" x2="50" y2="24" stroke="#06b6d4" strokeWidth="1.8" />
        <line x1="50" y1="76" x2="50" y2="88" stroke="#8b5cf6" strokeWidth="1.8" />
        <line x1="16" y1="50" x2="28" y2="50" stroke="#3b82f6" strokeWidth="1.8" />
        <line x1="72" y1="50" x2="84" y2="50" stroke="#3b82f6" strokeWidth="1.8" />
      </g>
    </svg>
  );
}
