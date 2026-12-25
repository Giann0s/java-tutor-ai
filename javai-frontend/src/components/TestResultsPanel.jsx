import './TestResultsPanel.css';
import { useEffect, useState } from 'react';
import api from '../api/axiosConfig';
import { QuestionCard } from './QuestionCard';

const formatScore = (value) => {
    if (value === null || value === undefined) return '—';
    return Number.isInteger(value) ? String(value) : value.toFixed(1);
};

const formatDateTime = (timestamp) => {
    if (!timestamp) return '—';
    return new Date(timestamp).toLocaleString('el-GR', {
        day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit'
    });
};

const formatStudentName = (lastName, firstName) =>
    `${lastName ?? ''} ${firstName ?? ''}`.trim() || '—';

const scoreClass = (percent) => {
    if (percent >= 85) return 'excellent';
    if (percent >= 50) return 'pass';
    return 'fail';
};

export function TestResultsPanel({ exerciseId }) {
    const [data, setData] = useState(null);
    const [isLoading, setIsLoading] = useState(true);
    const [error, setError] = useState(null);

    const [selectedStudentId, setSelectedStudentId] = useState(null);
    const [studentAttempt, setStudentAttempt] = useState(null);
    const [isAttemptLoading, setIsAttemptLoading] = useState(false);
    const [attemptError, setAttemptError] = useState(null);

    useEffect(() => {
        let cancelled = false;

        const fetchResults = async () => {
            setIsLoading(true);
            setError(null);
            try {
                const response = await api.get(`/exercise/professor/${exerciseId}/results`);
                if (!cancelled) setData(response.data);
            } catch (err) {
                if (cancelled) return;
                const detail = err.response?.data?.detail;
                setError(typeof detail === 'string' ? detail : 'Σφάλμα κατά τη φόρτωση των βαθμολογιών.');
            } finally {
                if (!cancelled) setIsLoading(false);
            }
        };

        fetchResults();
        return () => { cancelled = true; };
    }, [exerciseId]);

    useEffect(() => {
        if (selectedStudentId === null) return;

        let cancelled = false;

        const fetchStudentAttempt = async () => {
            try {
                const response = await api.get(
                    `/exercise/professor/${exerciseId}/results/${selectedStudentId}`
                );
                if (!cancelled) setStudentAttempt(response.data);
            } catch (err) {
                if (cancelled) return;
                const detail = err.response?.data?.detail;
                setAttemptError(
                    typeof detail === 'string'
                        ? detail
                        : 'Σφάλμα κατά τη φόρτωση των απαντήσεων του φοιτητή.'
                );
            } finally {
                if (!cancelled) setIsAttemptLoading(false);
            }
        };

        fetchStudentAttempt();
        return () => { cancelled = true; };
    }, [exerciseId, selectedStudentId]);

    const handleSelectStudent = (studentId) => {
        setSelectedStudentId(studentId);
        setStudentAttempt(null);
        setAttemptError(null);
        setIsAttemptLoading(true);
    };

    const handleBackToList = () => {
        setSelectedStudentId(null);
        setStudentAttempt(null);
        setAttemptError(null);
    };

    if (isLoading) {
        return <div className="test-results-message">Φόρτωση βαθμολογιών...</div>;
    }

    if (error) {
        return <div className="test-results-message error">{error}</div>;
    }

    if (!data) return null;

    if (selectedStudentId !== null) {
        const attemptPercent =
            studentAttempt && studentAttempt.max_score > 0
                ? (studentAttempt.total_score / studentAttempt.max_score) * 100
                : 0;

        return (
            <div className="test-results-panel">
                <div>
                    <button
                        type="button"
                        className="student-attempt-back-btn"
                        onClick={handleBackToList}
                    >
                        &larr; Πίσω στις βαθμολογίες
                    </button>
                </div>

                {isAttemptLoading ? (
                    <div className="test-results-message">Φόρτωση απαντήσεων φοιτητή...</div>
                ) : attemptError ? (
                    <div className="test-results-message error">{attemptError}</div>
                ) : studentAttempt && (
                    <>
                        <div className="student-attempt-header">
                            <div className="student-attempt-info">
                                <h2>{formatStudentName(studentAttempt.last_name, studentAttempt.first_name)}</h2>
                                <div className="student-attempt-meta">
                                    <span>{studentAttempt.email || '—'}</span>
                                    <span>&bull;</span>
                                    <span>Υποβολή: {formatDateTime(studentAttempt.completed_at)}</span>
                                </div>
                            </div>
                            <div className="student-attempt-score">
                                <span className={`score-pill ${scoreClass(attemptPercent)}`}>
                                    {formatScore(studentAttempt.total_score)} / {formatScore(studentAttempt.max_score)}
                                </span>
                                <span className="score-percent">{Math.round(attemptPercent)}%</span>
                            </div>
                        </div>

                        <div className="questions-list">
                            {studentAttempt.questions.map((q, index) => {
                                const qResult =
                                    q.score_awarded !== null && q.score_awarded !== undefined
                                        ? {
                                              is_correct: Boolean(q.is_correct),
                                              score_awarded: q.score_awarded,
                                              llm_feedback: q.llm_feedback,
                                          }
                                        : null;

                                return (
                                    <QuestionCard
                                        key={q.id}
                                        question={q}
                                        index={index}
                                        userAnswer=""
                                        onAnswerChange={() => {}}
                                        hasSolved={true}
                                        isSubmitting={false}
                                        questionResult={qResult}
                                        isProfessorView={false}
                                        isStudentReview={true}
                                    />
                                );
                            })}
                        </div>
                    </>
                )}
            </div>
        );
    }

    const { max_score, class_size, submitted_count, average_score, highest_score, lowest_score, results } = data;
    const percentOf = (score) => (max_score > 0 ? (score / max_score) * 100 : 0);

    return (
        <div className="test-results-panel">
            <div className="test-results-stats">
                <div className="test-results-stat">
                    <span className="stat-label">Υποβολές</span>
                    <span className="stat-value">{submitted_count} / {class_size}</span>
                </div>
                <div className="test-results-stat">
                    <span className="stat-label">Μέσος όρος</span>
                    <span className="stat-value">{formatScore(average_score)} / {formatScore(max_score)}</span>
                </div>
                <div className="test-results-stat">
                    <span className="stat-label">Μέγιστη</span>
                    <span className="stat-value">{formatScore(highest_score)}</span>
                </div>
                <div className="test-results-stat">
                    <span className="stat-label">Ελάχιστη</span>
                    <span className="stat-value">{formatScore(lowest_score)}</span>
                </div>
            </div>

            {results.length === 0 ? (
                <div className="test-results-message">Κανένας φοιτητής δεν έχει υποβάλει ακόμα αυτό το τεστ.</div>
            ) : (
                <div className="test-results-table-wrapper">
                    <table className="test-results-table">
                        <thead>
                            <tr>
                                <th>Φοιτητής</th>
                                <th>Email</th>
                                <th>Υποβολή</th>
                                <th className="score-col">Βαθμολογία</th>
                            </tr>
                        </thead>
                        <tbody>
                            {results.map((r) => {
                                const percent = percentOf(r.total_score);
                                return (
                                    <tr
                                        key={r.student_id}
                                        className="clickable-row"
                                        tabIndex={0}
                                        role="button"
                                        onClick={() => handleSelectStudent(r.student_id)}
                                        onKeyDown={(e) => {
                                            if (e.key === 'Enter' || e.key === ' ') {
                                                e.preventDefault();
                                                handleSelectStudent(r.student_id);
                                            }
                                        }}
                                    >
                                        <td className="student-name-cell">
                                            {formatStudentName(r.last_name, r.first_name)}
                                        </td>
                                        <td className="muted">{r.email || '—'}</td>
                                        <td className="muted">{formatDateTime(r.completed_at)}</td>
                                        <td className="score-col">
                                            <span className={`score-pill ${scoreClass(percent)}`}>
                                                {formatScore(r.total_score)} / {formatScore(max_score)}
                                            </span>
                                            <span className="score-percent">{Math.round(percent)}%</span>
                                            <span className="row-chevron">&rsaquo;</span>
                                        </td>
                                    </tr>
                                );
                            })}
                        </tbody>
                    </table>
                </div>
            )}
        </div>
    );
}
