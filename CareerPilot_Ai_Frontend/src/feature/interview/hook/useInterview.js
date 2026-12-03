import { useCallback, useContext, useEffect, useState } from "react";
import {
    generateInterviewReport,
    getInterviewReportById,
    getAllInterviewReports,
    generateResumePdf,
    evaluateMockAnswer,
} from "../services/interview.api.js";
import { InterviewContext } from "../interview.context.js";
import { useParams } from "react-router-dom";

export const useInterview = () => {
    const context = useContext(InterviewContext);
    const { interviewId } = useParams();
    const [error, setError] = useState(null);

    if (!context) {
        throw new Error("useInterview must be used within an InterviewProvider");
    }

    const { loading, setLoading, report, setReport, reports, setReports } = context;

    const generateReport = async ({ jobDescription, selfDescription, resumeFile }) => {
        setLoading(true);
        setError(null);
        let response = null;
        try {
            response = await generateInterviewReport({ jobDescription, selfDescription, resumeFile });
            setReport(response.interviewReport);
        } catch (err) {
            const msg = err?.response?.data?.message || err.message || "Failed to generate interview report.";
            setError(msg);
            console.error("[useInterview] generateReport error:", msg);
        } finally {
            setLoading(false);
        }

        return response?.interviewReport ?? null;
    };

    const getReportById = useCallback(async (targetId) => {
        setLoading(true);
        setError(null);
        let response = null;
        try {
            response = await getInterviewReportById(targetId);
            setReport(response.interviewReport);
        } catch (err) {
            const msg = err?.response?.data?.message || err.message || "Failed to load interview report.";
            setError(msg);
            setReport(null);
            console.error("[useInterview] getReportById error:", msg);
        } finally {
            setLoading(false);
        }
        return response?.interviewReport ?? null;
    }, [setLoading, setReport]);

    const getReports = useCallback(async () => {
        setLoading(true);
        setError(null);
        let response = null;
        try {
            response = await getAllInterviewReports();
            setReports(response?.interviewReports ?? []);
        } catch (err) {
            const msg = err?.response?.data?.message || err.message || "Failed to load reports.";
            setError(msg);
            console.error("[useInterview] getReports error:", msg);
        } finally {
            setLoading(false);
        }

        return response?.interviewReports ?? [];
    }, [setLoading, setReports]);

    const getResumePdf = async (interviewReportId) => {
        try {
            const response = await generateResumePdf({ interviewReportId });
            const url = window.URL.createObjectURL(new Blob([response], { type: "application/pdf" }));
            const link = document.createElement("a");
            link.href = url;
            link.setAttribute("download", `resume_${interviewReportId}.pdf`);
            document.body.appendChild(link);
            link.click();
            document.body.removeChild(link);
            window.URL.revokeObjectURL(url);
        } catch (err) {
            const msg = err?.response?.data?.message || err.message || "Failed to generate resume PDF.";
            setError(msg);
            console.error("[useInterview] getResumePdf error:", msg);
        }
    };

    const submitMockAnswer = async ({ targetInterviewId, section, questionIndex, userAnswer }) => {
        const data = await evaluateMockAnswer({
            interviewId: targetInterviewId,
            section,
            questionIndex,
            userAnswer,
        });

        setReport((prev) => {
            if (!prev) return prev;
            const field = section === "technical" ? "technicalQuestions" : "behavioralQuestions";
            const updatedList = (prev[field] || []).map((q, idx) =>
                idx === questionIndex
                    ? {
                        ...q,
                        userPracticeAnswer: data.userPracticeAnswer,
                        evaluation: data.evaluation,
                    }
                    : q
            );
            return { ...prev, [field]: updatedList };
        });

        return data.evaluation;
    };

    useEffect(() => {
        const timer = setTimeout(() => {
            if (interviewId) {
                getReportById(interviewId);
            } else {
                getReports();
            }
        }, 0);
        return () => clearTimeout(timer);
    }, [interviewId, getReportById, getReports]);

    return {
        loading,
        error,
        setError,
        report,
        reports,
        generateReport,
        getReportById,
        getReports,
        getResumePdf,
        submitMockAnswer,
    };
};
