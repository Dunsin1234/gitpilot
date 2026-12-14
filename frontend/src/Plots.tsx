import {
  ResponsiveContainer,
  BarChart,
  Bar,
  CartesianGrid,
  XAxis,
  YAxis,
  Tooltip,
  ReferenceLine,
} from "recharts";
export default function Plot({
  rows,
  unit = "s",
  onPick,
  median,
}: {
  rows: { name: string; value: number }[];
  unit?: string;
  onPick?: (i: number) => void;
  median?: number;
}) {
  return (
    <div className="plot">
      <ResponsiveContainer width="100%" height={rows.length * 42 + 44}>
        <BarChart
          data={rows}
          layout="vertical"
          margin={{ right: 26, left: 0, top: 10 }}
        >
          <CartesianGrid
            horizontal={false}
            stroke="var(--line)"
            strokeDasharray="3 4"
          />
          <XAxis
            type="number"
            unit={unit}
            tickLine={false}
            axisLine={false}
            tick={{ fill: "var(--muted)", fontSize: 11 }}
          />
          <YAxis
            type="category"
            dataKey="name"
            tickLine={false}
            axisLine={false}
            width={118}
            tick={{ fill: "var(--ink)", fontSize: 11 }}
          />
          <Tooltip
            cursor={{ fill: "var(--mint)" }}
            contentStyle={{
              background: "var(--surface)",
              borderColor: "var(--line)",
            }}
            itemStyle={{ color: "var(--pine)" }}
          />
          <Bar
            name={unit === "s" ? "Duration" : "Relative latency"}
            dataKey="value"
            unit={unit}
            barSize={16}
            radius={[0, 4, 4, 0]}
            fill="var(--pine)"
            cursor={onPick ? "pointer" : "default"}
            onClick={(_, j) => onPick?.(j)}
            isAnimationActive={false}
          />
          {median && (
            <ReferenceLine
              x={median}
              stroke="var(--ink)"
              strokeDasharray="4 3"
            />
          )}
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
