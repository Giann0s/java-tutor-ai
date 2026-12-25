import './QuestionCard.css';
import ReactMarkdown from 'react-markdown';
import { formatPromptText, formatJavaCode } from '../utils/formatters';
import { Editor } from '@monaco-editor/react';
import { useRef } from 'react';

export function QuestionCard({
    question,
    index,
    userAnswer,
    onAnswerChange,
    hasSolved,
    isSubmitting,
    questionResult,
    isProfessorView = false,
    isStudentReview = false
}) {
    const fileInputRef = useRef(null);

    const isMcq = question.question_type === 'mcq';
    const rawPrompt = isMcq ? question.content.text : question.content.description;

    const displayedAnswer = hasSolved && question.submitted_answer != null
        ? String(question.submitted_answer)
        : userAnswer;

    // Reads the java file and updates the state
    const handleFileUpload = (e) => {
        const file = e.target.files[0];
        if (!file) return;

        const reader = new FileReader();
        reader.onload = (event) => {
            const fileContent = event.target.result;
            onAnswerChange(question.id, fileContent);
        };
        reader.readAsText(file);
    };

    return (
        <div className="question-card">
            <div className="question-header">
                <span className="question-number">Ερώτημα {index + 1}</span>
                <div className="question-meta">
                    {question.content.difficulty && (
                        <span className="diff-badge">{question.content.difficulty}</span>
                    )}
                    <span className="points-badge">{question.points} πόντοι</span>
                </div>
            </div>

            <div className="question-prompt markdown-body">
                <ReactMarkdown>
                    {formatPromptText(rawPrompt)}
                </ReactMarkdown>
            </div>

            {/* Answer area for each type of exercise */}
            {isMcq ? (
                <div className="mcq-choices">
                    {question.choices.map((choice) => {
                        const isSelected = displayedAnswer === String(choice.id);

                        let statusClass = "";
                        if (hasSolved) {
                            if (choice.is_correct) statusClass = "correct-choice";
                            else if (isSelected) statusClass = "wrong-choice";
                        }

                        return (
                            <button
                                key={choice.id}
                                type="button"
                                className={`choice-btn ${isSelected ? 'selected' : ''} ${statusClass} ${isStudentReview ? 'choice-btn-review' : ''}`}
                                onClick={() => onAnswerChange(question.id, choice.id)}
                                disabled={hasSolved || isSubmitting}
                            >
                                <span>{choice.text}</span>
                                {isStudentReview && isSelected && (
                                    <span className={`choice-review-tag ${choice.is_correct ? 'tag-correct' : 'tag-wrong'}`}>
                                        Επιλογή φοιτητή
                                    </span>
                                )}
                                {isStudentReview && !isSelected && choice.is_correct && (
                                    <span className="choice-review-tag tag-correct">
                                        Σωστή απάντηση
                                    </span>
                                )}
                            </button>
                        );
                    })}
                </div>
            ) : (
                !isProfessorView ? (
                    !hasSolved && (
                    <div className="code-answer-section">
                        <div className="file-upload-container">
                            <div className="file-upload-row">
                                <label className="file-upload-label">
                                    Ανεβάστε αρχείο java:
                                </label>

                                <input
                                    ref={fileInputRef}
                                    type="file"
                                    accept=".java,.txt"
                                    onChange={handleFileUpload}
                                    disabled={isSubmitting}
                                    className="file-upload-input"
                                />
                            </div>
                            <p className="file-upload-help">Ή επεξεργαστείτε τον κώδικα απευθείας παρακάτω:</p>
                        </div>

                        <div className="editor-wrapper">
                            <Editor
                                height="350px"
                                defaultLanguage="java"
                                theme="vs-dark"
                                value={userAnswer}
                                onChange={(value) => {
                                    onAnswerChange(question.id, value || "")
                                    if (fileInputRef.current) {
                                        fileInputRef.current.value = null;
                                    }
                                } }
                                options={{
                                    readOnly: isSubmitting,
                                    minimap: { enabled: false },
                                    fontSize: 14,
                                    scrollBeyondLastLine: false,
                                    wordWrap: 'on'
                                }}
                            />
                        </div>
                    </div>
                    )
                ) : (
                    question.content.starting_code && (
                        <div className="solution-box">
                            <strong>Αρχικός Κώδικας</strong>
                            <pre className="reference-code">{formatJavaCode(question.content.starting_code)}</pre>
                        </div>
                    )

                )

            )}

            {!isMcq && !isProfessorView && hasSolved && displayedAnswer && (
                <div className="solution-box">
                    <strong>{isStudentReview ? 'Απάντηση φοιτητή:' : 'Η λύση σας:'}</strong>
                    <pre className="reference-code">{displayedAnswer}</pre>
                </div>
            )}

            {questionResult && (
                <div className={`feedback-box ${questionResult.is_correct ? 'feedback-success' : 'feedback-error'}`}>
                    <strong>Αξιολόγηση ({questionResult.score_awarded}/{question.points} πόντοι)</strong>
                    {questionResult.llm_feedback && (
                        <div className="markdown-body">
                            <ReactMarkdown>{questionResult.llm_feedback}</ReactMarkdown>
                        </div>
                    )}
                </div>
            )}

            {hasSolved && ((isMcq && question.content.explanation) || (!isMcq && question.correct_answer)) && (
                <div className="solution-box">
                    {isMcq && question.content.explanation && (
                        <>
                            <strong>Εξήγηση:</strong>
                            <div className="markdown-body">
                                <ReactMarkdown>{question.content.explanation}</ReactMarkdown>
                            </div>
                        </>
                    )}
                    {!isMcq && question.correct_answer && (
                        <>
                            <strong>Ενδεικτική Λύση:</strong>
                            <pre className="reference-code">{formatJavaCode(question.correct_answer)}</pre>
                        </>
                    )}
                </div>
            )}
        </div>

    );
}