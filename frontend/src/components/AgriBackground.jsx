import { Component, useEffect, useRef, useState } from 'react'
import GhostFibers from './reactbits/GhostFibers'
import Aurora from './reactbits/Aurora'
import Particles from './reactbits/Particles'

class WebGLBoundary extends Component {
  constructor(props) {
    super(props)
    this.state = { hasError: false }
  }

  static getDerivedStateFromError() {
    return { hasError: true }
  }

  render() {
    if (this.state.hasError) return this.props.fallback ?? null
    return this.props.children
  }
}

function useReducedMotionAndVisibility(ref) {
  const [prefersReduced, setPrefersReduced] = useState(() => {
    if (typeof window === 'undefined' || !window.matchMedia) return false
    return window.matchMedia('(prefers-reduced-motion: reduce)').matches
  })
  const [isVisible, setIsVisible] = useState(true)
  const [hasWebGL2, setHasWebGL2] = useState(true)

  useEffect(() => {
    try {
      const testCanvas = document.createElement('canvas')
      if (!testCanvas.getContext('webgl2')) {
        setHasWebGL2(false)
      }
    } catch {
      setHasWebGL2(false)
    }
  }, [])

  useEffect(() => {
    if (typeof window === 'undefined' || !window.matchMedia) return
    const mq = window.matchMedia('(prefers-reduced-motion: reduce)')
    const onChange = (e) => setPrefersReduced(e.matches)
    mq.addEventListener?.('change', onChange)
    return () => mq.removeEventListener?.('change', onChange)
  }, [])

  useEffect(() => {
    const el = ref.current
    if (!el || typeof IntersectionObserver === 'undefined') return
    const observer = new IntersectionObserver(
      ([entry]) => setIsVisible(entry.isIntersecting),
      { threshold: 0.05 }
    )
    observer.observe(el)
    return () => observer.disconnect()
  }, [ref])

  return { prefersReduced, isVisible, hasWebGL2 }
}

export function HeroGhostFibersBackground() {
  const wrapRef = useRef(null)
  const { prefersReduced, isVisible, hasWebGL2 } = useReducedMotionAndVisibility(wrapRef)

  return (
    <div
      ref={wrapRef}
      aria-hidden="true"
      className="pointer-events-none absolute inset-0 z-0 overflow-hidden agri-hero-surface"
    >
      {hasWebGL2 && !prefersReduced && (
        <WebGLBoundary fallback={null}>
          <div className="absolute inset-0 opacity-90">
            <GhostFibers
              glowColor="#174B38"
              lineColor="#2c7a5b"
              secondaryColor="#B7E36A"
              gradient="along"
              fiberStyle="lines"
              speed={0.28}
              layers={2}
              threads={42}
              waves={0.85}
              twist={1.0}
              volume={0.6}
              thickness={0.95}
              flow={0.35}
              foldGlow={0.8}
              particles={0.25}
              sparkle={0.15}
              glow={0.55}
              brightness={0.85}
              vignette={0.45}
              grain={0.04}
              mouseInteraction={true}
              hoverEffect="focus"
              mouseStrength={0.6}
              pulseOnClick={false}
              paused={!isVisible}
              dpr={1.25}
            />
          </div>
        </WebGLBoundary>
      )}
      <div className="pointer-events-none absolute inset-0 bg-gradient-to-r from-[#102C24]/75 via-[#102C24]/40 to-[#102C24]/55" />
    </div>
  )
}

export function AgriAuroraBackground({ className = '' }) {
  const wrapRef = useRef(null)
  const { prefersReduced, isVisible, hasWebGL2 } = useReducedMotionAndVisibility(wrapRef)

  return (
    <div
      ref={wrapRef}
      aria-hidden="true"
      className={`pointer-events-none absolute inset-0 z-0 overflow-hidden agri-hero-surface ${className}`}
    >
      {hasWebGL2 && !prefersReduced && (
        <WebGLBoundary fallback={null}>
          <div className="absolute inset-0">
            <Aurora
              colorStops={['#102C24', '#174B38', '#B7E36A', '#174B38']}
              amplitude={0.85}
              blend={0.55}
              speed={0.35}
              height={0.55}
              scale={1.0}
              glow={0.45}
              brightness={0.75}
              layers={2}
              direction="top"
              mouseInteraction={false}
              opacity={0.75}
              paused={!isVisible}
              dpr={1.25}
            />
          </div>
        </WebGLBoundary>
      )}
    </div>
  )
}

export function AgriParticlesBackground({ className = '' }) {
  const wrapRef = useRef(null)
  const { prefersReduced, isVisible, hasWebGL2 } = useReducedMotionAndVisibility(wrapRef)

  return (
    <div
      ref={wrapRef}
      aria-hidden="true"
      className={`pointer-events-none absolute inset-0 z-0 overflow-hidden agri-hero-surface ${className}`}
    >
      {hasWebGL2 && !prefersReduced && (
        <WebGLBoundary fallback={null}>
          <div className="absolute inset-0">
            <Particles
              particleCount={40}
              particleSpread={9}
              speed={0.04}
              particleColors={['#B7E36A', '#DDE7D5', '#2c7a5b']}
              moveParticlesOnHover={false}
              alphaParticles={true}
              particleBaseSize={72}
              sizeRandomness={0.8}
              glow={0.35}
              twinkle={0.2}
              clickBurst={false}
              opacity={0.55}
              paused={!isVisible}
              pixelRatio={1.25}
            />
          </div>
        </WebGLBoundary>
      )}
    </div>
  )
}
