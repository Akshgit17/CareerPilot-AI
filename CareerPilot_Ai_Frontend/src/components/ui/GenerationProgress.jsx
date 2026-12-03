import { useEffect, useState } from "react";
import { motion } from "motion/react";
import { Check, Loader2 } from "lucide-react";
import clsx from "clsx";

const PIPELINE_STEPS = [
    "Reading your resume and profile",
    "Analyzing target role requirements",
    "Evaluating skill match and gaps",
    "Building interview questions and prep plan",
];

export function GenerationProgress() {
    const [activeStep, setActiveStep] = useState(0);

    useEffect(() => {
        const interval = setInterval(() => {
            setActiveStep((prev) => (prev < PIPELINE_STEPS.length - 1 ? prev + 1 : prev));
        }, 2100);
        return () => clearInterval(interval);
    }, []);

    return (
        <motion.div
            className="generation-panel"
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.25 }}
        >
            <div className="generation-panel__head">
                <span className="generation-panel__spinner">
                    <Loader2 size={18} className="spin-icon" />
                </span>
                <div>
                    <h2>Building your interview plan</h2>
                    <p>Tailoring questions, skill gaps, and roadmap to this role.</p>
                </div>
            </div>

            <div className="generation-panel__steps">
                {PIPELINE_STEPS.map((label, idx) => {
                    const done = idx < activeStep;
                    const active = idx === activeStep;
                    return (
                        <div
                            key={label}
                            className={clsx(
                                "generation-panel__step",
                                active && "generation-panel__step--active",
                                done && "generation-panel__step--done"
                            )}
                        >
                            {done ? (
                                <Check size={15} />
                            ) : active ? (
                                <Loader2 size={15} className="spin-icon" />
                            ) : (
                                <span
                                    style={{
                                        width: 6,
                                        height: 6,
                                        marginLeft: 4,
                                        marginRight: 5,
                                        borderRadius: "50%",
                                        backgroundColor: "var(--border-medium)",
                                    }}
                                />
                            )}
                            <span>{label}</span>
                        </div>
                    );
                })}
            </div>
        </motion.div>
    );
}
