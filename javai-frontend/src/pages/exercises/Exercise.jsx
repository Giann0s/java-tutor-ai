import './Exercise.css';
import { useContext, useEffect, useState, useCallback } from 'react';
import api from '../../api/axiosConfig';
import AuthContext from '../../context/AuthContext';
import { Sidebar } from '../../components/Sidebar';
import { NewExerciseModal } from '../../components/NewExerciseModal';
import { QuestionCard } from '../../components/QuestionCard';
import { formatJavaCode } from '../../utils/formatters';
import { TopicsModal } from '../../components/TopicsModal';
import { SharedTestsModal } from '../../components/SharedTestsModal';
import { ErrorToast } from '../../components/ErrorToast';
import { TestResultsPanel } from '../../components/TestResultsPanel';

export function Exercise() {
    const { token, isProfessor, isUnassigned } = useContext(AuthContext);

    // States for the modal and sidebar
    const [exercises, setExercises] = useState([]);
    const [topics, setTopics] = useState([]);
    const [isModalOpen, setIsModalOpen] = useState(false);
    const [isTopicModalOpen, setIsTopicModalOpen] = useState(false);
    const [isSharedModalOpen, setIsSharedModalOpen] = useState(false);
    const [isGenerating, setIsGenerating] = useState(false);
    const [isUpdatingShare, setIsUpdatingShare] = useState(false);

    // States for the currect exercise
    const [currentExerciseId, setCurrentExerciseId] = useState(null);
    const [currentExercise, setCurrentExercise] = useState(null);
    const [activeView, setActiveView] = useState('questions');

    // States for the answers of the student
    const [userAnswers, setUserAnswers] = useState({});
    const [isSubmitting, setIsSubmitting] = useState(false);
    const [submissionResult, setSubmissionResult] = useState(null);

    const [exerciseError, setExerciseError] = useState(null);

    const clearExerciseError = useCallback(() => setExerciseError(null), []);

    // Fetch exercise history and topics
    useEffect(() => {
        const fetchInitialData = async () => {
            try {
                const topicRes = await api.get('/topics/');
                setTopics(topicRes.data);
            } catch (error) {
                console.error("Σφάλμα στη φόρτωση των topics: ", error);
            }

            try {
                const exerciseRes = await api.get('/exercise/');
                setExercises(exerciseRes.data);
            } catch (error) {
                console.error("Σφάλμα στη φόρτωση των ασκήσεων: ", error);
            }
        };

        if (token) {
            fetchInitialData();
        }
    }, [token]);

    // Fetch details of a specific exercise
    const fetchExerciseDetails = useCallback(async (exercise_id) => {
        try {
            const endpoint = isProfessor ? `/exercise/professor/${exercise_id}` : `/exercise/${exercise_id}`;

            const response = await api.get(endpoint);
            const data = response.data;
            setCurrentExercise(data);

            if (!isProfessor && !data.has_solved) {
                const initialAnswers = {};
                data.questions.forEach((q) => {
                    initialAnswers[q.id] = formatJavaCode(q.content.starting_code) || "";
                })
                setUserAnswers(initialAnswers);
            }
        } catch (error) {
            console.error("Σφάλμα στην φόρτωση της άσκησης: ", error);
        }
    }, [isProfessor])

    useEffect(() => {
        if (currentExerciseId !== null) {
            // eslint-disable-next-line react-hooks/set-state-in-effect
            setSubmissionResult(null);
            setActiveView('questions');
            fetchExerciseDetails(currentExerciseId);
        }

    }, [currentExerciseId, fetchExerciseDetails]);

    // New exercise
    const handleGenerateExercise = async (type, data) => {
        setIsGenerating(true);
        try {
            let response;
            if (isProfessor) {
                const endpoint = type === 'code' ? '/exercise/code/test' : '/exercise/test';
                response = await api.post(endpoint, data);
            } else {
                const endpoint = type === 'code' ? '/exercise/code' : '/exercise/mcq';
                const params = {};
                if (data?.topic_id) params.topic_id = data.topic_id;
                if (type === 'mcq' && data?.num_questions) params.num_questions = data.num_questions;
                response = await api.post(endpoint, null, { params });
            }

            const updatedList = await api.get('/exercise/');
            setExercises(updatedList.data);

            setCurrentExerciseId(response.data.exercise_id);
            setIsModalOpen(false);
        } catch (error) {
            console.error("Σφάλμα κατά την δημιουργία άσκησης: ", error);

            let errorText;
            if (!error.response) {
                errorText = "Δεν υπάρχει σύνδεση με τον server. Παρακαλώ δοκιμάστε ξανά.";
            } else if (error.response.status === 503) {
                errorText = "Το AI είναι απασχολημένο αυτή τη στιγμή και δεν μπορεί να δημιουργήσει άσκηση. Παρακαλώ δοκιμάστε ξανά σε λίγο.";
            } else {
                const detail = error.response.data?.detail;
                errorText = typeof detail === 'string' ? detail : "Παρουσιάστηκε σφάλμα κατά την δημιουργία της άσκησης.";
            }

            setExerciseError({ id: crypto.randomUUID(), text: errorText });
        } finally {
            setIsGenerating(false);
        }
    };

    const handleAnswerChange = (questionId, value) => {
        setUserAnswers((prev) => ({
            ...prev,
            [questionId]: String(value)
        }));
    };

    const refreshExercises = async () => {
        try {
            const updatedList = await api.get('/exercise/');
            setExercises(updatedList.data);
        } catch (error) {
            console.error("Σφάλμα στη φόρτωση των ασκήσεων: ", error);
        }
    };

    const showError = (error, fallback) => {
        const detail = error.response?.data?.detail;
        setExerciseError({ id: crypto.randomUUID(), text: typeof detail === 'string' ? detail : fallback });
    };

    const handleToggleShare = async () => {
        if (!currentExercise || isUpdatingShare) return;
        setIsUpdatingShare(true);
        try {
            const response = await api.patch(`/exercise/${currentExercise.id}/share`, {
                shared: !currentExercise.shared_with_professors
            });
            setCurrentExercise((prev) => ({ ...prev, shared_with_professors: response.data.shared_with_professors }));
            setExercises((prev) => prev.map((e) => (e.id === response.data.id ? response.data : e)));
        } catch (error) {
            showError(error, "Σφάλμα κατά την κοινοποίηση του τεστ.");
        } finally {
            setIsUpdatingShare(false);
        }
    };

    const handleToggleInClass = async () => {
        if (!currentExercise || isUpdatingShare) return;
        setIsUpdatingShare(true);
        try {
            if (currentExercise.in_my_class) {
                await api.delete(`/exercise/${currentExercise.id}/class`);
            } else {
                await api.post(`/exercise/${currentExercise.id}/class`);
            }
            setCurrentExercise((prev) => ({ ...prev, in_my_class: !prev.in_my_class }));
            await refreshExercises();
        } catch (error) {
            showError(error, "Σφάλμα κατά την ενημέρωση της τάξης.");
        } finally {
            setIsUpdatingShare(false);
        }
    };

    // Submit exercise
    const handleSubmitExercise = async () => {
        if (!currentExercise || isSubmitting) return;

        const unanswered = currentExercise.questions.some(
            (q) => !userAnswers[q.id] || userAnswers[q.id].trim() === ""
        );
        if (unanswered) {
            const errorText = "Παρακαλώ απαντήστε σε όλα τα ερωτήματα πριν την υποβολή.";
            setExerciseError({ id: crypto.randomUUID(), text: errorText });
            return;
        }

        setIsSubmitting(true);
        try {
            const payload = {
                answers: currentExercise.questions.map((q) => ({
                    question_id: q.id,
                    provided_answer: userAnswers[q.id]
                }))
            };

            const response = await api.post(`/exercise/${currentExercise.id}/submit`, payload);
            setSubmissionResult(response.data);

            await fetchExerciseDetails(currentExercise.id);
        } catch (error) {
            console.error("Σφάλμα κατά την υποβολή: ", error);

            let errorText;
            if (!error.response) {
                errorText = "Δεν υπάρχει σύνδεση με τον server. Παρακαλώ δοκιμάστε ξανά.";
            } else if (error.response.status === 503) {
                errorText = "Το AI είναι απασχολημένο αυτή τη στιγμή και δεν μπορεί να αξιολογήσει την άσκηση. Παρακαλώ δοκιμάστε ξανά σε λίγο.";
            } else {
                const detail = error.response.data?.detail;
                errorText = typeof detail === 'string' ? detail : "Σφάλμα κατά την υποβολή της άσκησης.";
            }

            setExerciseError({ id: crypto.randomUUID(), text: errorText });
        } finally {
            setIsSubmitting(false);
        }
    };

    if (!token) return null;

    const canViewResults = isProfessor && !isUnassigned && !!currentExercise?.in_my_class;
    const showResults = canViewResults && activeView === 'results';


    return (
        <div className="home-layout">
            <Sidebar
                mode="exercises"
                items={exercises}
                currentId={currentExerciseId}
                setCurrentId={setCurrentExerciseId}
                handleNewAction={() => setIsModalOpen(true)}
                handleNewTopic={() => setIsTopicModalOpen(true)}
                handleSharedTests={() => setIsSharedModalOpen(true)}
            />

            <main className="main-exercise-area">
                {isUnassigned && (
                    <div className="class-notice-banner">
                        {isProfessor
                            ? "Δεν έχετε αντιστοιχιστεί ακόμα σε τάξη. Η δημιουργία τεστ και η διαχείριση ύλης θα ενεργοποιηθούν μόλις ο διαχειριστής σας αναθέσει μια τάξη."
                            : "Λειτουργία εξάσκησης: δεν έχετε αντιστοιχιστεί ακόμα σε τάξη. Μπορείτε να κάνετε ασκήσεις στα βασικά κεφάλαια."}
                    </div>
                )}
                {!currentExercise ? (
                    <div className="empty-exercise-state">
                        <h2>Επιλέξτε μια άσκηση από το ιστορικό ή δημιουργήστε μια νέα!</h2>
                    </div>
                ) : (
                    <div className="exercise-container">
                        <div className="exercise-header">
                            <div>
                                <h1>{currentExercise.title}</h1>
                                {currentExercise.keywords && (
                                    <span className="topic-badge">#{currentExercise.keywords}</span>
                                )}
                            </div>
                            {!isProfessor && currentExercise.has_solved && (
                                <span className="solved-badge">Ολοκληρωμένη</span>
                            )}
                            {isProfessor && currentExercise.is_official && (
                                <div className="exercise-owner-actions">
                                    {currentExercise.is_owner ? (
                                        <label className="share-toggle">
                                            <input
                                                type="checkbox"
                                                checked={currentExercise.shared_with_professors}
                                                onChange={handleToggleShare}
                                                disabled={isUpdatingShare}
                                            />
                                            Κοινόχρηστο με άλλους καθηγητές
                                        </label>
                                    ) : (
                                        <button
                                            type="button"
                                            className={`shared-test-btn ${currentExercise.in_my_class ? 'remove' : 'add'}`}
                                            onClick={handleToggleInClass}
                                            disabled={isUpdatingShare || isUnassigned}
                                        >
                                            {currentExercise.in_my_class ? 'Αφαίρεση από την τάξη μου' : 'Προσθήκη στην τάξη μου'}
                                        </button>
                                    )}
                                </div>
                            )}
                        </div>

                        {canViewResults && (
                            <div className="exercise-view-tabs">
                                <button
                                    type="button"
                                    className={`exercise-view-tab ${showResults ? '' : 'active'}`}
                                    onClick={() => setActiveView('questions')}
                                >
                                    Ερωτήσεις
                                </button>
                                <button
                                    type="button"
                                    className={`exercise-view-tab ${showResults ? 'active' : ''}`}
                                    onClick={() => setActiveView('results')}
                                >
                                    Βαθμολογίες φοιτητών
                                </button>
                            </div>
                        )}

                        {showResults ? (
                            <TestResultsPanel key={currentExercise.id} exerciseId={currentExercise.id} />
                        ) : (<>
                        {submissionResult ? (
                            <div className="score-banner">
                                <strong>{submissionResult.message}</strong> — Βαθμολογία: {submissionResult.total_score}
                            </div>
                        ) : (!isProfessor && currentExercise.has_solved && currentExercise.total_score != null && (
                            <div className="score-banner">
                                <strong>Βαθμολογία:</strong> {currentExercise.total_score}
                            </div>
                        ))}

                        <div className="questions-list">
                            {currentExercise.questions.map((q, index) => {
                                const qResult = submissionResult?.results?.find((r) => r.question_id === q.id);

                                return (
                                    <QuestionCard
                                        key={q.id}
                                        question={q}
                                        index={index}
                                        userAnswer={userAnswers[q.id] || ""}
                                        onAnswerChange={handleAnswerChange}
                                        hasSolved={isProfessor || currentExercise.has_solved}
                                        isSubmitting={isSubmitting}
                                        questionResult={qResult}
                                        isProfessorView={isProfessor}
                                    />
                                );
                            })}
                        </div>

                        {!isProfessor && !currentExercise.has_solved && (
                            <div className="submit-section">
                                <button
                                    className="submit-exercise-btn"
                                    onClick={handleSubmitExercise}
                                    disabled={isSubmitting}
                                >
                                    {isSubmitting ? 'Αξιολόγηση...' : 'Υποβολή Απάντησης'}
                                </button>
                            </div>
                        )}
                        </>)}
                    </div>
                )}
            </main>

            <NewExerciseModal
                isOpen={isModalOpen}
                onClose={() => setIsModalOpen(false)}
                topics={topics}
                onGenerate={handleGenerateExercise}
                isGenerating={isGenerating}
                isProfessor={isProfessor}
            />

            {isProfessor && (
                <TopicsModal
                    isOpen={isTopicModalOpen}
                    onClose={() => setIsTopicModalOpen(false)}
                    topics={topics}
                    setTopics={setTopics}
                />
            )}

            {isProfessor && !isUnassigned && (
                <SharedTestsModal
                    isOpen={isSharedModalOpen}
                    onClose={() => setIsSharedModalOpen(false)}
                    onPreview={(id) => {
                        if (id === currentExerciseId) {
                            fetchExerciseDetails(id);
                        } else {
                            setCurrentExerciseId(id);
                        }
                    }}
                    onChanged={refreshExercises}
                />
            )}

            <ErrorToast
                key={exerciseError?.id}
                message={exerciseError?.text}
                onClose={clearExerciseError}
                duration={5000}
            />
        </div>
    );
}