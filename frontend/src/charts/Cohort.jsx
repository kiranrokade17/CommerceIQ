import { useEffect, useRef } from 'react'
import Plotly from 'plotly.js-cartesian-dist-min'
import { periodText } from '../utils/metrics'

export default function Cohort({ data, dark }) {
  const ref = useRef(null)
  useEffect(() => {
    const node = ref.current
    const dates = Array.from(new Set(data.map((r) => r.cohort)))
    const ages = Array.from({ length: Math.max(...data.map((r) => r.age)) }, (_, i) => i + 1)
    const matrix = dates.map((date) =>
      ages.map((age) => data.find((x) => x.cohort === date && x.age === age)),
    )
    const labels = dates.map((x) => periodText(x, 'month'))
    Plotly.newPlot(
      node,
      [
        {
          type: 'heatmap',
          x: ages,
          y: labels,
          z: matrix.map((row) => row.map((d) => d?.retention_pct ?? null)),
          zmin: 0,
          customdata: matrix.map((row) => row.map((d) => (d ? [d.active, d.members] : [null, null]))),
          hovertemplate:
            '%{y} · Month %{x}<br>%{customdata[0]} of %{customdata[1]} buyers · %{z:.2f}%<extra></extra>',
          colorscale: [
            [0, dark ? '#30365b' : '#ebedff'],
            [1, '#5144e7'],
          ],
          xgap: 3,
          ygap: 3,
          hoverongaps: false,
          colorbar: { ticksuffix: '%', thickness: 10 },
        },
      ],
      {
        margin: { l: 68, t: 12, b: 44, r: 20 },
        height: Math.max(250, dates.length * 25),
        paper_bgcolor: 'transparent',
        plot_bgcolor: 'transparent',
        font: { family: 'Inter Variable', color: dark ? '#c0c9db' : '#52607c' },
        xaxis: {
          title: { text: 'Months after first purchase', font: { size: 12 } },
          tickmode: 'array',
          tickvals: ages,
          showgrid: false,
        },
        yaxis: { type: 'category', autorange: 'reversed', showgrid: false },
      },
      { displayModeBar: false, scrollZoom: false, responsive: true },
    )
    const observer = new ResizeObserver(() => Plotly.Plots.resize(node))
    observer.observe(node)
    return () => {
      observer.disconnect()
      Plotly.purge(node)
    }
  }, [data, dark])
  return (
    <div className="cohort-frame">
      <div ref={ref} className="cohort-plot" />
    </div>
  )
}
