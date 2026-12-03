import { useEffect, useState } from "react";
import { motion } from "motion/react";

export function ScoreGauge({ score = 0, label }) {
    const clamped = Math.max(0, Math.min(100, Number(score) || 0));
    const [displayScore, setDisplayScore] = useState(0);

    useEffect(() => {
        let frameId;
        const duration = 650;
        const start = performance.now();

        const tick = (now) => {
            const progress = Math.min((now - start) / duration, 1);
            const eased = 1 - Math.pow(1 - progress, 3);
            setDisplayScore(Math.round(clamped * eased));
            if (progress < 1) {
                frameId = requestAnimationFrame(tick);
            }
        };

        frameId = requestAnimationFrame(tick);
        return () => cancelAnimationFrame(frameId);
    }, [clamped]);

    const size = 114;
    const strokeWidth = 7;
    const radius = (size - strokeWidth) / 2;
    const circumference = 2 * Math.PI * radius;
    const offset = circumference - (clamped / 100) * circumference;

    const strokeColor =
        clamped >= 80
            ? "var(--accent-emerald)"
            : clamped >= 60
                ? "var(--accent-amber)"
                : "var(--accent-rose)";

    return (
        <div className="score-gauge">
            <div className="score-gauge__svg-wrap">
                <svg className="score-gauge__svg" width={size} height={size}>
                    <circle
                        className="score-gauge__track"
                        cx={size / 2}
                        cy={size / 2}
                        r={radius}
                        strokeWidth={strokeWidth}
                    />
                    <motion.circle
                        className="score-gauge__arc"
                        cx={size / 2}
                        cy={size / 2}
                        r={radius}
                        strokeWidth={strokeWidth}
                        stroke={strokeColor}
                        strokeDasharray={circumference}
                        initial={{ strokeDashoffset: circumference }}
                        animate={{ strokeDashoffset: offset }}
                        transition={{ duration: 0.75, ease: [0.16, 1, 0.3, 1] }}
                    />
                </svg>
                <div className="score-gauge__center">
                    <span className="score-gauge__number tabular-nums">{displayScore}</span>
                    <span className="score-gauge__unit">MATCH / 100</span>
                </div>
            </div>
            {label && (
                <p className="score-gauge__caption" style={{ color: strokeColor }}>
                    {label}
                </p>
            )}
        </div>
    );
}

export function MetricBar({ label, value = 0, color = "var(--accent-sky)" }) {
    const pct = Math.max(0, Math.min(100, Number(value) || 0));
    return (
        <div className="metric-bar">
            <div className="metric-bar__top">
                <span>{label}</span>
                <strong className="tabular-nums">{pct}%</strong>
            </div>
            <div className="metric-bar__track">
                <motion.div
                    className="metric-bar__fill"
                    style={{ backgroundColor: color }}
                    initial={{ width: 0 }}
                    animate={{ width: `${pct}%` }}
                    transition={{ duration: 0.65, ease: [0.16, 1, 0.3, 1] }}
                />
            </div>
        </div>
    );
}
