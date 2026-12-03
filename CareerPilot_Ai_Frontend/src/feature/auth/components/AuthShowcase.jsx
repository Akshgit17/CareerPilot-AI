import { CheckCircle2, Compass, FileText, Target } from "lucide-react";

const HIGHLIGHTS = [
    {
        icon: Target,
        title: "Role-specific questions",
        desc: "Technical and behavioral prompts tailored to your background and the job description.",
    },
    {
        icon: CheckCircle2,
        title: "Clear skill-gap plan",
        desc: "See what matches, what is missing, and follow a day-by-day preparation schedule.",
    },
    {
        icon: FileText,
        title: "Tailored resume export",
        desc: "Download a clean, formatted resume aligned to the role in one click.",
    },
];

export function AuthShowcase() {
    return (
        <aside className="auth-shell__showcase">
            <div className="auth-shell__brand">
                <span className="auth-shell__brand-mark" aria-hidden="true">
                    <Compass size={16} strokeWidth={2.2} />
                </span>
                <span>CareerPilot</span>
            </div>

            <div className="auth-shell__preview">
                <div style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
                    <h2 className="auth-shell__headline">
                        Prepare with clarity, walk in confident.
                    </h2>
                    <p className="auth-shell__subcopy">
                        Upload your resume and paste the job description to get a focused
                        preparation plan, practice feedback, and a role-ready resume.
                    </p>
                </div>

                <div className="auth-shell__highlights">
                    {HIGHLIGHTS.map((item) => {
                        const Icon = item.icon;
                        return (
                            <div key={item.title} className="auth-shell__highlight-item">
                                <span className="auth-shell__highlight-icon">
                                    <Icon size={16} />
                                </span>
                                <div>
                                    <h3>{item.title}</h3>
                                    <p>{item.desc}</p>
                                </div>
                            </div>
                        );
                    })}
                </div>
            </div>

            <p className="auth-shell__footnote">
                CareerPilot &bull; Built for focused interview preparation.
            </p>
        </aside>
    );
}
