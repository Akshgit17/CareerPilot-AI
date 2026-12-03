import { useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { AnimatePresence, motion } from "motion/react";
import {
    ArrowLeft,
    CheckCircle2,
    ChevronDown,
    Code2,
    Database,
    Download,
    Loader2,
    Map as MapIcon,
    MessageSquare,
    Sparkles,
} from "lucide-react";
import "../style/interview.css";
import { useInterview } from "../hook/useInterview.js";
import { AppHeader } from "../../../components/layout/AppHeader.jsx";
import { SpotlightCard } from "../../../components/ui/SpotlightCard.jsx";
import { AnimatedTabs } from "../../../components/ui/AnimatedTabs.jsx";
import { MetricBar, ScoreGauge } from "../../../components/ui/ScoreGauge.jsx";

const QuestionCard = ({ item, index, section, interviewId, onEvaluate, open, onToggle }) => {
    const [practiceText, setPracticeText] = useState(item.userPracticeAnswer || "");
    const [evaluating, setEvaluating] = useState(false);
    const [evalError, setEvalError] = useState("");

    const handleEvaluate = async () => {
        setEvalError("");
        if (practiceText.trim().length < 10) {
            setEvalError("Write at least 10 characters before evaluating.");
            return;
        }
        setEvaluating(true);
        try {
            await onEvaluate({
                targetInterviewId: interviewId,
                section,
                questionIndex: index,
                userAnswer: practiceText,
            });
        } catch (err) {
            setEvalError(err?.response?.data?.message || err.message || "Evaluation failed.");
        } finally {
            setEvaluating(false);
        }
    };

    return (
        <SpotlightCard className="q-item">
            <button
                type="button"
                className="q-item__trigger"
                onClick={onToggle}
                aria-expanded={open}
            >
                <span className="q-item__index tabular-nums">
                    {String(index + 1).padStart(2, "0")}
                </span>
                <span className="q-item__question">{item.question}</span>
                {item.evaluation?.score && (
                    <span className="q-item__score-pill tabular-nums">
                        {item.evaluation.score}/10
                    </span>
                )}
                <ChevronDown
                    size={16}
                    className={`q-item__chevron ${open ? "q-item__chevron--open" : ""}`}
                />
            </button>

            <AnimatePresence initial={false}>
                {open && (
                    <motion.div
                        className="q-item__body"
                        initial={{ height: 0, opacity: 0 }}
                        animate={{ height: "auto", opacity: 1 }}
                        exit={{ height: 0, opacity: 0 }}
                        transition={{ duration: 0.22, ease: [0.16, 1, 0.3, 1] }}
                    >
                        <div className="q-item__body-inner">
                            <div className="q-item__block">
                                <span className="q-item__label q-item__label--intention">
                                    Interviewer Intention
                                </span>
                                <p>{item.intention}</p>
                            </div>

                            <div className="q-item__block">
                                <span className="q-item__label q-item__label--answer">
                                    Reference Answer
                                </span>
                                <p>{item.answer}</p>
                            </div>

                            {item.citations?.length > 0 && (
                                <div className="q-item__block">
                                    <span className="q-item__label q-item__label--sources">
                                        Related Topics
                                    </span>
                                    <div className="citation-row">
                                        {item.citations.map((cit, i) => (
                                            <span key={i} className="citation-badge" title={cit.snippet}>
                                                <span>{cit.title}</span>
                                            </span>
                                        ))}
                                    </div>
                                </div>
                            )}

                            <div className="practice-studio">
                                <span className="q-item__label q-item__label--practice">
                                    Practice Your Answer
                                </span>
                                <textarea
                                    className="practice-studio__textarea"
                                    value={practiceText}
                                    onChange={(e) => setPracticeText(e.target.value)}
                                    placeholder="Write how you would answer this question in an interview..."
                                />
                                <div className="practice-studio__actions">
                                    <span className="practice-studio__error">{evalError}</span>
                                    <button
                                        type="button"
                                        className="button secondary-button"
                                        onClick={handleEvaluate}
                                        disabled={evaluating}
                                        style={{ padding: "0.45rem 0.85rem", fontSize: "0.8rem" }}
                                    >
                                        {evaluating ? (
                                            <>
                                                <Loader2 size={14} className="spin-icon" />
                                                <span>Scoring...</span>
                                            </>
                                        ) : (
                                            <>
                                                <Sparkles size={14} />
                                                <span>Evaluate Answer</span>
                                            </>
                                        )}
                                    </button>
                                </div>

                                {item.evaluation && (
                                    <div className="eval-card">
                                        <div className="eval-card__top">
                                            <strong>Score: {item.evaluation.score} / 10</strong>
                                        </div>
                                        <p className="eval-card__feedback">{item.evaluation.feedback}</p>

                                        {item.evaluation.strengths?.length > 0 && (
                                            <div>
                                                <span className="eval-card__list-title eval-card__list-title--good">
                                                    Strengths
                                                </span>
                                                <ul>
                                                    {item.evaluation.strengths.map((s, idx) => (
                                                        <li key={idx}>{s}</li>
                                                    ))}
                                                </ul>
                                            </div>
                                        )}

                                        {item.evaluation.missingPoints?.length > 0 && (
                                            <div>
                                                <span className="eval-card__list-title eval-card__list-title--miss">
                                                    Missing Points
                                                </span>
                                                <ul>
                                                    {item.evaluation.missingPoints.map((m, idx) => (
                                                        <li key={idx}>{m}</li>
                                                    ))}
                                                </ul>
                                            </div>
                                        )}

                                        {item.evaluation.improvedAnswer && (
                                            <div>
                                                <span className="eval-card__list-title eval-card__list-title--rev">
                                                    Suggested Improvement
                                                </span>
                                                <p className="eval-card__revised">
                                                    {item.evaluation.improvedAnswer}
                                                </p>
                                            </div>
                                        )}
                                    </div>
                                )}
                            </div>
                        </div>
                    </motion.div>
                )}
            </AnimatePresence>
        </SpotlightCard>
    );
};

const RoadMapDay = ({ day }) => (
    <SpotlightCard className="roadmap-card">
        <div className="roadmap-card__head">
            <span className="roadmap-card__day tabular-nums">Day {day.day}</span>
            <h3>{day.focus}</h3>
        </div>
        <ul className="roadmap-card__tasks">
            {day.tasks.map((task, i) => (
                <li key={i}>
                    <CheckCircle2 size={14} style={{ flexShrink: 0, marginTop: 3, color: "var(--text-muted)" }} />
                    <span>{task}</span>
                </li>
            ))}
        </ul>
        {day.citations?.length > 0 && (
            <div className="citation-row">
                {day.citations.map((cit, i) => (
                    <span key={i} className="citation-badge" title={cit.snippet}>
                        <span>{cit.title}</span>
                    </span>
                ))}
            </div>
        )}
    </SpotlightCard>
);

const Interview = () => {
    const [activeNav, setActiveNav] = useState("technical");
    const [openKeys, setOpenKeys] = useState({ "technical-0": true, "behavioral-0": true });
    const [pdfDownloading, setPdfDownloading] = useState(false);

    const toggleQuestion = (section, index) => {
        const key = `${section}-${index}`;
        setOpenKeys((prev) => ({ ...prev, [key]: !prev[key] }));
    };

    const setAllInSection = (section, count, expand) => {
        setOpenKeys((prev) => {
            const next = { ...prev };
            for (let i = 0; i < count; i++) {
                next[`${section}-${i}`] = expand;
            }
            return next;
        });
    };

    const isAllOpen = (section, count) => {
        if (!count) return false;
        for (let i = 0; i < count; i++) {
            if (!openKeys[`${section}-${i}`]) return false;
        }
        return true;
    };

    const { report, loading, error, getResumePdf, submitMockAnswer } = useInterview();
    const { interviewId } = useParams();
    const navigate = useNavigate();

    const handleDownloadResume = async () => {
        setPdfDownloading(true);
        try {
            await getResumePdf(interviewId);
        } finally {
            setPdfDownloading(false);
        }
    };

    if (loading) {
        return (
            <div className="interview-shell canvas-grid">
                <AppHeader breadcrumb="Loading report..." />
                <div className="workspace-skeleton">
                    <div className="skeleton-block" style={{ height: 40, width: 320 }} />
                    <div className="skeleton-block" style={{ height: 480, width: "100%" }} />
                </div>
            </div>
        );
    }

    if (error || !report) {
        return (
            <div className="interview-shell canvas-grid">
                <AppHeader breadcrumb="Not found" />
                <SpotlightCard className="empty-error-card">
                    <h1>Unable to load interview report</h1>
                    <p>{error || "The requested interview plan could not be found."}</p>
                    <button
                        type="button"
                        className="button primary-button"
                        onClick={() => navigate("/")}
                    >
                        Back to Workspace
                    </button>
                </SpotlightCard>
            </div>
        );
    }

    const navItems = [
        {
            id: "technical",
            label: "Technical",
            icon: <Code2 size={15} />,
            count: report.technicalQuestions?.length ?? 0,
        },
        {
            id: "behavioral",
            label: "Behavioral",
            icon: <MessageSquare size={15} />,
            count: report.behavioralQuestions?.length ?? 0,
        },
        {
            id: "roadmap",
            label: "Roadmap",
            icon: <MapIcon size={15} />,
            count: report.preparationPlan?.length ?? 0,
        },
        {
            id: "sources",
            label: "Study Notes",
            icon: <Database size={15} />,
            count: report.retrievedSources?.length ?? 0,
        },
    ];

    const scoreLabel =
        report.matchScore >= 80
            ? "Strong alignment with role"
            : report.matchScore >= 60
                ? "Moderate alignment — close key gaps"
                : "Targeted preparation recommended";

    const downloadButton = (
        <button
            type="button"
            onClick={handleDownloadResume}
            disabled={pdfDownloading}
            className="button primary-button"
            style={{ padding: "0.45rem 0.85rem", fontSize: "0.8rem" }}
        >
            {pdfDownloading ? (
                <>
                    <Loader2 size={14} className="spin-icon" />
                    <span>Exporting PDF...</span>
                </>
            ) : (
                <>
                    <Download size={14} />
                    <span>Download Resume</span>
                </>
            )}
        </button>
    );

    return (
        <div className="interview-shell canvas-grid">
            <AppHeader
                breadcrumb={report.title || "Interview Strategy"}
                rightSlot={downloadButton}
            />

            <div className="interview-workbench">
                {/* Left Navigation */}
                <aside className="rail-nav">
                    <SpotlightCard className="rail-nav__card">
                        <button
                            type="button"
                            className="rail-nav__back"
                            onClick={() => navigate("/")}
                        >
                            <ArrowLeft size={14} />
                            <span>All Plans</span>
                        </button>

                        <span className="rail-nav__section-label">Report Sections</span>

                        <AnimatedTabs
                            items={navItems}
                            activeId={activeNav}
                            onChange={(nextId) => setActiveNav(nextId)}
                            orientation="vertical"
                            layoutGroupId="report-sections"
                        />
                    </SpotlightCard>
                </aside>

                {/* Center Content */}
                <main className="report-main">
                    <AnimatePresence mode="wait">
                        <motion.div
                            key={activeNav}
                            initial={{ opacity: 0, y: 5 }}
                            animate={{ opacity: 1, y: 0 }}
                            exit={{ opacity: 0, y: -4 }}
                            transition={{ duration: 0.18, ease: [0.16, 1, 0.3, 1] }}
                            style={{ display: "flex", flexDirection: "column", gap: "1rem" }}
                        >
                            {activeNav === "technical" && (
                                <>
                                    <div className="section-bar">
                                        <div className="section-bar__title">
                                            <h1>Technical Questions</h1>
                                            <span className="tabular-nums">
                                                {report.technicalQuestions.length} items
                                            </span>
                                        </div>
                                        <button
                                            type="button"
                                            className="button secondary-button"
                                            style={{ padding: "0.38rem 0.7rem", fontSize: "0.76rem" }}
                                            onClick={() =>
                                                setAllInSection(
                                                    "technical",
                                                    report.technicalQuestions.length,
                                                    !isAllOpen("technical", report.technicalQuestions.length)
                                                )
                                            }
                                        >
                                            {isAllOpen("technical", report.technicalQuestions.length)
                                                ? "Collapse all"
                                                : "Expand all"}
                                        </button>
                                    </div>
                                    <div className="q-stack">
                                        {report.technicalQuestions.map((q, i) => (
                                            <QuestionCard
                                                key={i}
                                                item={q}
                                                index={i}
                                                section="technical"
                                                interviewId={interviewId}
                                                onEvaluate={submitMockAnswer}
                                                open={Boolean(openKeys[`technical-${i}`])}
                                                onToggle={() => toggleQuestion("technical", i)}
                                            />
                                        ))}
                                    </div>
                                </>
                            )}

                            {activeNav === "behavioral" && (
                                <>
                                    <div className="section-bar">
                                        <div className="section-bar__title">
                                            <h1>Behavioral Questions</h1>
                                            <span className="tabular-nums">
                                                {report.behavioralQuestions.length} items
                                            </span>
                                        </div>
                                        <button
                                            type="button"
                                            className="button secondary-button"
                                            style={{ padding: "0.38rem 0.7rem", fontSize: "0.76rem" }}
                                            onClick={() =>
                                                setAllInSection(
                                                    "behavioral",
                                                    report.behavioralQuestions.length,
                                                    !isAllOpen("behavioral", report.behavioralQuestions.length)
                                                )
                                            }
                                        >
                                            {isAllOpen("behavioral", report.behavioralQuestions.length)
                                                ? "Collapse all"
                                                : "Expand all"}
                                        </button>
                                    </div>
                                    <div className="q-stack">
                                        {report.behavioralQuestions.map((q, i) => (
                                            <QuestionCard
                                                key={i}
                                                item={q}
                                                index={i}
                                                section="behavioral"
                                                interviewId={interviewId}
                                                onEvaluate={submitMockAnswer}
                                                open={Boolean(openKeys[`behavioral-${i}`])}
                                                onToggle={() => toggleQuestion("behavioral", i)}
                                            />
                                        ))}
                                    </div>
                                </>
                            )}

                            {activeNav === "roadmap" && (
                                <>
                                    <div className="section-bar">
                                        <div className="section-bar__title">
                                            <h1>Preparation Roadmap</h1>
                                            <span className="tabular-nums">
                                                {report.preparationPlan.length}-day schedule
                                            </span>
                                        </div>
                                    </div>
                                    <div className="roadmap-timeline">
                                        {report.preparationPlan.map((day) => (
                                            <RoadMapDay key={day.day} day={day} />
                                        ))}
                                    </div>
                                </>
                            )}

                            {activeNav === "sources" && (
                                <>
                                    <div className="section-bar">
                                        <div className="section-bar__title">
                                            <h1>Study Notes &amp; References</h1>
                                            <span className="tabular-nums">
                                                {(report.retrievedSources || []).length} topics
                                            </span>
                                        </div>
                                    </div>
                                    <div className="q-stack">
                                        {(report.retrievedSources || []).length === 0 ? (
                                            <SpotlightCard className="rag-source-card">
                                                <p className="rag-source-card__snippet">
                                                    No study references were recorded for this report.
                                                </p>
                                            </SpotlightCard>
                                        ) : (
                                            report.retrievedSources.map((src, idx) => (
                                                <SpotlightCard key={idx} className="rag-source-card">
                                                    <div className="rag-source-card__head">
                                                        <strong>{src.title}</strong>
                                                        <span className="rag-source-card__score">
                                                            {src.category}
                                                        </span>
                                                    </div>
                                                    <p className="rag-source-card__snippet">{src.snippet}</p>
                                                </SpotlightCard>
                                            ))
                                        )}
                                    </div>
                                </>
                            )}
                        </motion.div>
                    </AnimatePresence>
                </main>

                {/* Right ATS Inspector */}
                <aside className="inspector-rail">
                    <SpotlightCard className="inspector-rail__card">
                        <span className="inspector-rail__label">Role Fit</span>
                        <ScoreGauge score={report.matchScore} label={scoreLabel} />

                        {report.atsBreakdown && (
                            <div className="inspector-rail__bars">
                                <MetricBar
                                    label="Skill Match"
                                    value={report.atsBreakdown.keywordScore}
                                    color="var(--accent-emerald)"
                                />
                                <MetricBar
                                    label="Experience Fit"
                                    value={report.atsBreakdown.semanticScore}
                                    color="var(--accent-sky)"
                                />
                            </div>
                        )}
                    </SpotlightCard>

                    {report.atsBreakdown?.matchedSkills?.length > 0 && (
                        <SpotlightCard className="inspector-rail__card">
                            <span className="inspector-rail__label">Matched Skills</span>
                            <div className="skill-chip-wrap">
                                {report.atsBreakdown.matchedSkills.map((skill, i) => (
                                    <span key={i} className="skill-chip skill-chip--matched">
                                        {skill}
                                    </span>
                                ))}
                            </div>
                        </SpotlightCard>
                    )}

                    <SpotlightCard className="inspector-rail__card">
                        <span className="inspector-rail__label">Identified Skill Gaps</span>
                        <div className="skill-chip-wrap">
                            {report.skillGaps.map((gap, i) => (
                                <span key={i} className={`skill-chip skill-chip--${gap.severity}`}>
                                    {gap.skill}
                                </span>
                            ))}
                        </div>
                    </SpotlightCard>
                </aside>
            </div>
        </div>
    );
};

export default Interview;
