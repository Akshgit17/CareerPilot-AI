import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { motion } from "motion/react";
import {
    AlertCircle,
    ArrowRight,
    ArrowUpRight,
    Briefcase,
    Database,
    FileCheck2,
    UserCheck,
} from "lucide-react";
import "../style/home.css";
import { useInterview } from "../hook/useInterview.js";
import { AppHeader } from "../../../components/layout/AppHeader.jsx";
import { SpotlightCard } from "../../../components/ui/SpotlightCard.jsx";
import { FileDropzone } from "../../../components/ui/FileDropzone.jsx";
import { GenerationProgress } from "../../../components/ui/GenerationProgress.jsx";

const SAMPLE_JDS = [
    {
        label: "Backend Engineer",
        text: "Backend Software Engineer — Design and scale reliable backend services, REST APIs, database schemas, caching layers, and automated test suites in production.",
    },
    {
        label: "Full-Stack Engineer",
        text: "Full-Stack Engineer — Build responsive React interfaces and scalable backend APIs, optimize database queries, and collaborate across product and design.",
    },
    {
        label: "Software Intern",
        text: "Software Engineering Intern — Work on full-stack web features, data structures & algorithms problem solving, API integrations, and unit testing.",
    },
];

const Home = () => {
    const { loading, error, setError, generateReport, reports } = useInterview();
    const [jobDescription, setJobDescription] = useState("");
    const [selfDescription, setSelfDescription] = useState("");
    const [selectedFile, setSelectedFile] = useState(null);
    const [validationError, setValidationError] = useState("");
    const [isGenerating, setIsGenerating] = useState(false);

    const navigate = useNavigate();

    const handleFileSelect = (file) => {
        setValidationError("");
        if (!file) {
            setSelectedFile(null);
            return;
        }
        if (file.size > 5 * 1024 * 1024) {
            setValidationError("Resume file exceeds the 5 MB limit.");
            setSelectedFile(null);
            return;
        }
        setSelectedFile(file);
    };

    const handleGenerateReport = async () => {
        setValidationError("");
        setError(null);

        if (!jobDescription.trim()) {
            setValidationError("Paste a target job description or select a sample preset first.");
            return;
        }

        if (!selectedFile && !selfDescription.trim()) {
            setValidationError("Upload a PDF/DOCX resume or write a brief self-description.");
            return;
        }

        setIsGenerating(true);
        try {
            const data = await generateReport({
                jobDescription,
                selfDescription,
                resumeFile: selectedFile,
            });
            if (data && data._id) {
                navigate(`/interview/${data._id}`);
            }
        } finally {
            setIsGenerating(false);
        }
    };

    const activeError = validationError || error;

    return (
        <div className="workspace-shell canvas-grid">
            <AppHeader breadcrumb="Workspace" />

            <main className="home-main">
                {isGenerating ? (
                    <GenerationProgress />
                ) : (
                    <>
                        <motion.section
                            className="home-hero"
                            initial={{ opacity: 0, y: 8 }}
                            animate={{ opacity: 1, y: 0 }}
                            transition={{ duration: 0.25 }}
                        >
                            <div className="home-hero__text">
                                <h1>Interview Strategy Workbench</h1>
                                <p>
                                    Upload your resume and paste a target role to uncover skill
                                    gaps, practice role-specific questions, and export a tailored ATS resume.
                                </p>
                            </div>

                            <div className="home-hero__presets">
                                <span className="home-hero__preset-label">Presets:</span>
                                {SAMPLE_JDS.map((sample) => (
                                    <button
                                        key={sample.label}
                                        type="button"
                                        className="preset-chip"
                                        onClick={() => {
                                            setJobDescription(sample.text);
                                            if (validationError) setValidationError("");
                                        }}
                                    >
                                        {sample.label}
                                    </button>
                                ))}
                            </div>
                        </motion.section>

                        {activeError && (
                            <div className="alert-banner" role="alert">
                                <AlertCircle size={16} />
                                <span>{activeError}</span>
                            </div>
                        )}

                        <motion.div
                            initial={{ opacity: 0, y: 10 }}
                            animate={{ opacity: 1, y: 0 }}
                            transition={{ duration: 0.28, delay: 0.04 }}
                        >
                            <SpotlightCard className="workbench-card">
                                <div className="workbench-card__grid">
                                    {/* Left Pane - Target Job Description */}
                                    <div className="workbench-card__pane workbench-card__pane--left">
                                        <div className="workbench-card__pane-head">
                                            <div className="workbench-card__pane-title">
                                                <Briefcase size={15} />
                                                <h2>Target Job Description</h2>
                                            </div>
                                            <span className="pill-tag">Required</span>
                                        </div>

                                        <div className="field-textarea-wrap">
                                            <textarea
                                                value={jobDescription}
                                                onChange={(e) => {
                                                    setJobDescription(e.target.value);
                                                    if (validationError) setValidationError("");
                                                }}
                                                className="field-textarea"
                                                placeholder="Paste the role responsibilities, required stack, and qualifications..."
                                                maxLength={5000}
                                            />
                                            <span className="char-counter tabular-nums">
                                                {jobDescription.length} / 5000
                                            </span>
                                        </div>
                                    </div>

                                    {/* Right Pane - Candidate Profile */}
                                    <div className="workbench-card__pane">
                                        <div className="workbench-card__pane-head">
                                            <div className="workbench-card__pane-title">
                                                <UserCheck size={15} />
                                                <h2>Candidate Profile</h2>
                                            </div>
                                            <span className="pill-tag pill-tag--accent">PDF / DOCX</span>
                                        </div>

                                        <FileDropzone
                                            file={selectedFile}
                                            onFileSelect={handleFileSelect}
                                            onClear={() => setSelectedFile(null)}
                                        />

                                        <div className="or-rule">or add notes</div>

                                        <div style={{ display: "flex", flexDirection: "column", gap: "0.45rem" }}>
                                            <label className="field-label-row" htmlFor="selfDescription">
                                                <span>Summary &amp; Key Projects</span>
                                            </label>
                                            <textarea
                                                id="selfDescription"
                                                name="selfDescription"
                                                value={selfDescription}
                                                onChange={(e) => {
                                                    setSelfDescription(e.target.value);
                                                    if (validationError) setValidationError("");
                                                }}
                                                className="field-textarea field-textarea--compact"
                                                placeholder="Highlight projects, tech stack, or target emphasis if uploading without a full resume..."
                                            />
                                        </div>

                                        <p className="subtle-note">
                                            <FileCheck2 size={13} style={{ verticalAlign: "-2px", marginRight: 5 }} />
                                            Either a resume file or summary notes is needed to calculate your role match score.
                                        </p>
                                    </div>
                                </div>

                                <div className="workbench-card__footer">
                                    <span className="workbench-card__footer-meta">
                                        <Database size={14} />
                                        Tailored questions, skill gap analysis &amp; PDF resume export
                                    </span>

                                    <button
                                        type="button"
                                        className="button primary-button"
                                        onClick={handleGenerateReport}
                                    >
                                        <span>Generate Strategy</span>
                                        <ArrowRight size={15} />
                                    </button>
                                </div>
                            </SpotlightCard>
                        </motion.div>

                        {/* Recent Reports */}
                        {(loading || reports.length > 0) && (
                            <section className="reports-section">
                                <div className="reports-section__head">
                                    <h2>Recent Interview Plans</h2>
                                    <span className="tabular-nums">
                                        {loading ? "Syncing..." : `${reports.length} saved`}
                                    </span>
                                </div>

                                <div className="reports-section__grid">
                                    {loading && reports.length === 0 ? (
                                        <>
                                            <div className="skeleton-block" style={{ height: 112 }} />
                                            <div className="skeleton-block" style={{ height: 112 }} />
                                            <div className="skeleton-block" style={{ height: 112 }} />
                                        </>
                                    ) : (
                                        reports.map((rep) => {
                                            const scoreTier =
                                                rep.matchScore >= 80
                                                    ? "score--high"
                                                    : rep.matchScore >= 60
                                                        ? "score--mid"
                                                        : "score--low";
                                            return (
                                                <SpotlightCard
                                                    key={rep._id}
                                                    interactive
                                                    className="report-card"
                                                    onClick={() => navigate(`/interview/${rep._id}`)}
                                                >
                                                    <div className="report-card__top">
                                                        <h3>{rep.title || "Untitled Position"}</h3>
                                                        <ArrowUpRight size={16} className="report-card__arrow" />
                                                    </div>

                                                    <div className="report-card__bottom">
                                                        <span className="report-card__date">
                                                            {new Date(rep.createdAt).toLocaleDateString(undefined, {
                                                                month: "short",
                                                                day: "numeric",
                                                                year: "numeric",
                                                            })}
                                                        </span>
                                                        <span className={`report-card__score tabular-nums ${scoreTier}`}>
                                                            {rep.matchScore}% Match
                                                        </span>
                                                    </div>
                                                </SpotlightCard>
                                            );
                                        })
                                    )}
                                </div>
                            </section>
                        )}
                    </>
                )}
            </main>
        </div>
    );
};

export default Home;
