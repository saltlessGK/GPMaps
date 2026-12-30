import { useEffect, useRef } from 'react'
import { useQuery } from '@tanstack/react-query'
import { api } from '../lib/api'

type Point = [longitude: number, latitude: number]
type Events = { features: { geometry: { coordinates: Point } }[] }

const TILT = 28 // degrees; brings the northern hemisphere towards the viewer
const RADIANS = Math.PI / 180

// Turns a place on Earth into a place on the flat canvas, seen from far away.
// "depth" is above 0 on the side facing us and below 0 on the far side.
function project([longitude, latitude]: Point, centre: number) {
  const across = (longitude - centre) * RADIANS
  const up = latitude * RADIANS
  const tilt = TILT * RADIANS
  return {
    x: Math.cos(up) * Math.sin(across),
    y: Math.cos(tilt) * Math.sin(up) - Math.sin(tilt) * Math.cos(up) * Math.cos(across),
    depth: Math.sin(tilt) * Math.sin(up) + Math.cos(tilt) * Math.cos(up) * Math.cos(across),
  }
}

// A globe made of dots. The orange points are the real events from our API.
export default function Globe() {
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const { data: land } = useQuery({
    queryKey: ['land-dots'],
    queryFn: async (): Promise<Point[]> => (await fetch('/data/land-dots.json')).json(),
    staleTime: Infinity,
  })
  const { data: events } = useQuery({
    queryKey: ['globe-events'],
    queryFn: async () => {
      const result = await api<Events>('/events')
      return result.features.map((event) => event.geometry.coordinates)
    },
    staleTime: Infinity,
  })

  useEffect(() => {
    const canvas = canvasRef.current
    const pen = canvas?.getContext('2d')
    if (!canvas || !pen || !land) return

    const stopMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    let frame = 0

    const draw = (time: number) => {
      const size = canvas.clientWidth * window.devicePixelRatio
      if (canvas.width !== size) canvas.width = canvas.height = size
      const radius = canvas.width / 2
      // Turns slowly from side to side, so the three conflicts stay in view.
      const centre = 62 + (stopMotion ? 0 : 26 * Math.sin(time / 9000))

      const plot = (point: Point, width: number, colour: string) => {
        const { x, y, depth } = project(point, centre)
        if (depth <= 0) return
        pen.globalAlpha = 0.15 + 0.85 * depth // dots fade towards the edge
        pen.fillStyle = colour
        pen.beginPath()
        pen.arc(radius + x * radius, radius - y * radius, width * radius, 0, 2 * Math.PI)
        pen.fill()
      }

      pen.clearRect(0, 0, canvas.width, canvas.height)
      land.forEach((point) => plot(point, 0.0042, '#58c4e8'))
      events?.forEach((point) => {
        plot(point, 0.028, 'rgba(255, 138, 61, 0.28)')
        plot(point, 0.011, '#ff8a3d')
      })
      if (!stopMotion) frame = requestAnimationFrame(draw)
    }
    frame = requestAnimationFrame(draw)
    return () => cancelAnimationFrame(frame)
  }, [land, events])

  return (
    <div className="globe">
      <canvas ref={canvasRef} aria-hidden="true" />
      {events && <p>Orange points are the {events.length} verified events in GPMaps.</p>}
    </div>
  )
}