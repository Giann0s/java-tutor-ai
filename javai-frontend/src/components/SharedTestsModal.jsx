import './TopicsModal.css';
import './SharedTestsModal.css';
import { useEffect, useState } from 'react';
import api from '../api/axiosConfig';

export function SharedTestsModal({ isOpen, onClose, onPreview, onChanged }) {
    const [tests, setTests] = useState([]);
    const [isLoading, setIsLoading] = useState(false);
    const [busyId, setBusyId] = useState(null);
    const [error, setError] = useState('');

    useEffect(() => {
        const fetchShared = async () => {
            setIsLoading(true);
            setError('');
            try {
                const response = await api.get('/exercise/shared');
                setTests(response.data);
            } catch (err) {
                setError(err.response?.data?.detail || "Αδυναμία φόρτωσης των κοινόχρηστων τεστ.");
            } finally {
                setIsLoading(false);
            }
        };

        if (isOpen) {
            fetchShared();
        }
    }, [isOpen]);

    if (!isOpen) return null;

    const handleToggleClass = async (test) => {
        setBusyId(test.id);
        setError('');
        try {
            if (test.in_my_class) {
                await api.delete(`/exercise/${test.id}/class`);
            } else {
                await api.post(`/exercise/${test.id}/class`);
            }
            setTests((prev) => prev.map((t) => (t.id === test.id ? { ...t, in_my_class: !t.in_my_class } : t)));
            onChanged?.();
        } catch (err) {
            setError(err.response?.data?.detail || "Σφάλμα κατά την ενημέρωση της τάξης.");
        } finally {
            setBusyId(null);
        }
    };

    return (
        <div className="modal-overlay" onClick={onClose}>
            <div className="modal-content topics-modal-content" onClick={(e) => e.stopPropagation()}>
                <div className="modal-header">
                    <h2>Κοινόχρηστα Τεστ</h2>
                    <button className="modal-close-btn" onClick={onClose}>&#10005;</button>
                </div>

                <p className="shared-tests-hint">
                    Εμφανίζονται μόνο τα τεστ άλλων καθηγητών των οποίων όλα τα κεφάλαια ανήκουν στην ύλη της τάξης σας.
                </p>

                {error && <p className="topic-error-msg">{error}</p>}

                <div className="topics-list-container">
                    {isLoading ? (
                        <p className="shared-tests-hint">Φόρτωση...</p>
                    ) : tests.length === 0 ? (
                        <p className="shared-tests-hint">Δεν υπάρχουν διαθέσιμα κοινόχρηστα τεστ για την ύλη σας.</p>
                    ) : tests.map((t) => (
                        <div key={t.id} className="topic-item-card">
                            <div className="topic-item-info">
                                <span className="topic-item-name">
                                    {t.title}
                                    {t.in_my_class && <span className="shared-in-class-tag">Στην τάξη μου</span>}
                                </span>
                                <span className="topic-item-desc">
                                    {t.creator_name} · {t.question_count} ερωτήσεις
                                    {t.topic_names.length > 0 && ` · ${t.topic_names.join(', ')}`}
                                </span>
                            </div>
                            <div className="shared-test-actions">
                                <button
                                    type="button"
                                    className="shared-test-btn"
                                    onClick={() => { onPreview(t.id); onClose(); }}
                                >
                                    Προβολή
                                </button>
                                <button
                                    type="button"
                                    className={`shared-test-btn ${t.in_my_class ? 'remove' : 'add'}`}
                                    onClick={() => handleToggleClass(t)}
                                    disabled={busyId === t.id}
                                >
                                    {t.in_my_class ? 'Αφαίρεση' : 'Προσθήκη'}
                                </button>
                            </div>
                        </div>
                    ))}
                </div>
            </div>
        </div>
    );
}
