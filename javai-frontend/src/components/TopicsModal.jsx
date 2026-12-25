import './TopicsModal.css';
import { useState } from 'react';
import api from '../api/axiosConfig';

const NAME_MIN_LENGTH = 3;
const DESCRIPTION_MIN_LENGTH = 10;

function formatApiError(err, fallback) {
    const detail = err.response?.data?.detail;
    if (typeof detail === 'string') return detail;
    if (Array.isArray(detail) && detail.length > 0) {
        return detail.map((d) => d.msg).filter(Boolean).join(' ') || fallback;
    }
    return fallback;
}

export function TopicsModal({ isOpen, onClose, topics, setTopics }) {
    const [name, setName] = useState('');
    const [description, setDescription] = useState('');
    const [editingId, setEditingId] = useState(null);
    const [editingIsDefault, setEditingIsDefault] = useState(false);
    const [isSaving, setIsSaving] = useState(false);
    const [error, setError] = useState('');

    if (!isOpen) return null;

    const resetForm = () => {
        setName('');
        setDescription('');
        setEditingId(null);
        setEditingIsDefault(false);
        setError('');
    };

    const handleEditClick = (topic) => {
        setEditingId(topic.id);
        setEditingIsDefault(!!topic.is_default);
        setName(topic.name);
        setDescription(topic.description || '');
        setError('');
    };

    const handleSubmit = async (e) => {
        e.preventDefault();
        const trimmedName = name.trim();
        const trimmedDescription = description.trim();

        if (trimmedName.length < NAME_MIN_LENGTH) {
            setError(`Το όνομα πρέπει να έχει τουλάχιστον ${NAME_MIN_LENGTH} χαρακτήρες.`);
            return;
        }
        if (trimmedDescription.length < DESCRIPTION_MIN_LENGTH) {
            setError(`Η περιγραφή πρέπει να έχει τουλάχιστον ${DESCRIPTION_MIN_LENGTH} χαρακτήρες.`);
            return;
        }

        setIsSaving(true);
        setError('');

        try {
            if (editingId) {
                // Στέλνουμε μόνο ό,τι άλλαξε. Στα προεπιλεγμένα κεφάλαια δεν στέλνεται ποτέ όνομα
                const original = topics.find((t) => t.id === editingId);
                const payload = {};
                if (!editingIsDefault && trimmedName !== original?.name) payload.name = trimmedName;
                if (trimmedDescription !== (original?.description || '')) payload.description = trimmedDescription;

                if (Object.keys(payload).length === 0) {
                    resetForm();
                    return;
                }

                const response = await api.patch(`/topics/${editingId}`, payload);
                setTopics((prev) => prev.map((t) => (t.id === editingId ? response.data : t)));
            } else {
                const response = await api.post('/topics/', {
                    name: trimmedName,
                    description: trimmedDescription
                });
                setTopics((prev) => [...prev, response.data]);
            }
            resetForm();
        } catch (err) {
            setError(formatApiError(err, "Σφάλμα κατά την αποθήκευση του κεφαλαίου."));
        } finally {
            setIsSaving(false);
        }
    };

    const handleDelete = async (topicId) => {
        if (!window.confirm("Είστε σίγουροι ότι θέλετε να αφαιρέσετε αυτό το κεφάλαιο από την ύλη της τάξης σας;")) return;
        try {
            await api.delete(`/topics/${topicId}`);
            setTopics((prev) => prev.filter((t) => t.id !== topicId));
            if (editingId === topicId) resetForm();
        } catch (err) {
            alert(formatApiError(err, "Σφάλμα κατά τη διαγραφή του κεφαλαίου."));
        }
    };

    return (
        <div className="modal-overlay" onClick={!isSaving ? onClose : undefined}>
            <div className="modal-content topics-modal-content" onClick={(e) => e.stopPropagation()}>
                <div className="modal-header">
                    <h2>Διαχείριση Κεφαλαίων Ύλης</h2>
                    <button className="modal-close-btn" onClick={onClose} disabled={isSaving}>
                        &#10005;
                    </button>
                </div>

                <form onSubmit={handleSubmit} className="modal-form">
                    {error && <p className="topic-error-msg">{error}</p>}

                    <div className="form-group">
                        <label>{editingId ? 'Επεξεργασία Κεφαλαίου' : 'Νέο Κεφάλαιο'}</label>
                        <input
                            type="text"
                            className="topic-input"
                            placeholder={`Όνομα Κεφαλαίου (τουλάχιστον ${NAME_MIN_LENGTH} χαρακτήρες)`}
                            value={name}
                            onChange={(e) => setName(e.target.value)}
                            disabled={isSaving || editingIsDefault}
                            title={editingIsDefault ? 'Το όνομα των προεπιλεγμένων κεφαλαίων δεν μπορεί να αλλάξει' : undefined}
                            required
                        />
                        {editingIsDefault && (
                            <p className="topic-hint">
                                Προεπιλεγμένο κεφάλαιο: μπορείτε να αλλάξετε μόνο την περιγραφή.
                            </p>
                        )}
                        <textarea
                            className="topic-textarea"
                            placeholder={`Περιγραφή κεφαλαίου (τουλάχιστον ${DESCRIPTION_MIN_LENGTH} χαρακτήρες)...`}
                            value={description}
                            onChange={(e) => setDescription(e.target.value)}
                            disabled={isSaving}
                            rows={3}
                            required
                        />
                    </div>

                    <div className="modal-actions">
                        {editingId && (
                            <button type="button" className="cancel-btn" onClick={resetForm} disabled={isSaving}>
                                Ακύρωση Επεξεργασίας
                            </button>
                        )}
                        <button type="submit" className="generate-btn" disabled={isSaving}>
                            {isSaving ? 'Αποθήκευση...' : editingId ? 'Ενημέρωση' : 'Προσθήκη Κεφαλαίου'}
                        </button>
                    </div>
                </form>

                <div className="topics-list-section">
                    <h4 className="topics-list-title">
                        Υπάρχοντα Κεφάλαια ({topics.length})
                    </h4>
                    <div className="topics-list-container">
                        {topics.map((t) => (
                            <div key={t.id} className="topic-item-card">
                                <div className="topic-item-info">
                                    <strong className="topic-item-name">
                                        {t.name}
                                        {t.is_default && <span className="topic-default-badge">Προεπιλογή</span>}
                                    </strong>
                                    <span className="topic-item-desc">{t.description}</span>
                                </div>
                                <div className="topic-item-actions">
                                    <button
                                        type="button"
                                        className="topic-action-btn edit-btn"
                                        onClick={() => handleEditClick(t)}
                                        title={t.is_default ? 'Επεξεργασία περιγραφής' : 'Επεξεργασία'}
                                    >
                                        ✎
                                    </button>
                                    {!t.is_default && (
                                        <button
                                            type="button"
                                            className="topic-action-btn delete-btn"
                                            onClick={() => handleDelete(t.id)}
                                            title="Διαγραφή"
                                        >
                                            &#10005;
                                        </button>
                                    )}
                                </div>
                            </div>
                        ))}
                    </div>
                </div>
            </div>
        </div>
    )
}