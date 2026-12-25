import { useEffect, useState } from 'react';
import api from '../api/axiosConfig';
import './AdminUserModal.css';
import './AdminClassModal.css';

export function AdminClassModal({ isOpen, onClose, classId, setClassId, users, onChanged }) {
    const isEditMode = Boolean(classId);

    const [details, setDetails] = useState(null);
    const [name, setName] = useState('');
    const [maxStudents, setMaxStudents] = useState(25);
    const [professorId, setProfessorId] = useState('');
    const [selectedStudents, setSelectedStudents] = useState([]);
    const [error, setError] = useState('');
    const [isSubmitting, setIsSubmitting] = useState(false);

    useEffect(() => {
        const load = async () => {
            setError('');
            setSelectedStudents([]);
            if (!classId) {
                setDetails(null);
                setName('');
                setMaxStudents(25);
                setProfessorId('');
                return;
            }
            try {
                const response = await api.get(`/classes/${classId}`);
                applyDetails(response.data);
            } catch (err) {
                setError(err.response?.data?.detail || "Αδυναμία φόρτωσης της τάξης.");
            }
        };

        if (isOpen) {
            load();
        }
    }, [classId, isOpen]);

    if (!isOpen) return null;

    function applyDetails(data) {
        setDetails(data);
        setName(data.name);
        setMaxStudents(data.max_students);
        setProfessorId(data.professor ? String(data.professor.id) : '');
    }

    const run = async (action) => {
        setError('');
        setIsSubmitting(true);
        try {
            await action();
        } catch (err) {
            const detail = err.response?.data?.detail;
            setError(typeof detail === 'string' ? detail : "Παρουσιάστηκε σφάλμα.");
        } finally {
            setIsSubmitting(false);
        }
    };

    const availableProfessors = users.filter(
        (u) => u.role === 'professor' && (!u.assigned_class_id || u.assigned_class_id === classId)
    );

    const classStudentIds = new Set((details?.students || []).map((s) => s.id));
    const candidateStudents = users
        .filter((u) => u.role === 'student' && !classStudentIds.has(u.id))
        .sort((a, b) => Number(Boolean(a.assigned_class_id)) - Number(Boolean(b.assigned_class_id)));

    const freeSeats = details ? details.max_students - details.student_count : 0;

    const handleCreate = (e) => {
        e.preventDefault();
        run(async () => {
            const response = await api.post('/classes/', {
                name: name.trim(),
                max_students: Number(maxStudents),
                professor_id: professorId ? Number(professorId) : null
            });
            await onChanged();
            setClassId(response.data.id);
            applyDetails(response.data);
        });
    };

    const handleSaveInfo = (e) => {
        e.preventDefault();
        run(async () => {
            const response = await api.patch(`/classes/${classId}`, {
                name: name.trim(),
                max_students: Number(maxStudents)
            });
            applyDetails(response.data);
            await onChanged();
        });
    };

    const handleProfessorChange = (value) => {
        run(async () => {
            const response = await api.put(`/classes/${classId}/professor`, {
                professor_id: value ? Number(value) : null
            });
            applyDetails(response.data);
            await onChanged();
        });
    };

    const toggleStudent = (id) => {
        setSelectedStudents((prev) => (prev.includes(id) ? prev.filter((s) => s !== id) : [...prev, id]));
    };

    const handleAddStudents = () => {
        if (selectedStudents.length === 0) return;
        run(async () => {
            const response = await api.post(`/classes/${classId}/students`, { student_ids: selectedStudents });
            applyDetails(response.data);
            setSelectedStudents([]);
            await onChanged();
        });
    };

    const handleRemoveStudent = (student) => {
        if (!window.confirm(`Αφαίρεση του/της ${student.first_name} ${student.last_name} από την τάξη;`)) return;
        run(async () => {
            const response = await api.delete(`/classes/${classId}/students/${student.id}`);
            applyDetails(response.data);
            await onChanged();
        });
    };

    return (
        <div className="admin-modal-overlay" onClick={!isSubmitting ? onClose : undefined}>
            <div className="admin-modal-card admin-class-modal-card" onClick={(e) => e.stopPropagation()}>
                <div className="admin-modal-header">
                    <h2>{isEditMode ? `Διαχείριση Τάξης «${details?.name ?? ''}»` : 'Νέα Τάξη'}</h2>
                    <button className="admin-modal-close-btn" onClick={onClose} disabled={isSubmitting}>
                        &#10005;
                    </button>
                </div>

                <div className="admin-modal-form">
                    {error && <p className="admin-modal-error">{error}</p>}

                    <form onSubmit={isEditMode ? handleSaveInfo : handleCreate} className="admin-class-info-form">
                        <div className="admin-form-row">
                            <div className="admin-form-group">
                                <label>Όνομα Τάξης</label>
                                <input
                                    type="text"
                                    className="admin-form-input"
                                    value={name}
                                    onChange={(e) => setName(e.target.value)}
                                    disabled={isSubmitting}
                                    minLength={2}
                                    required
                                />
                            </div>
                            <div className="admin-form-group">
                                <label>Μέγιστος αριθμός φοιτητών</label>
                                <input
                                    type="number"
                                    className="admin-form-input"
                                    min={1}
                                    max={100}
                                    value={maxStudents}
                                    onChange={(e) => setMaxStudents(e.target.value)}
                                    disabled={isSubmitting}
                                    required
                                />
                            </div>
                        </div>

                        {!isEditMode && (
                            <div className="admin-form-group">
                                <label>Καθηγητής (προαιρετικά)</label>
                                <select
                                    className="admin-form-input"
                                    value={professorId}
                                    onChange={(e) => setProfessorId(e.target.value)}
                                    disabled={isSubmitting}
                                >
                                    <option value="">— Χωρίς καθηγητή —</option>
                                    {availableProfessors.map((p) => (
                                        <option key={p.id} value={p.id}>{p.first_name} {p.last_name} ({p.email})</option>
                                    ))}
                                </select>
                            </div>
                        )}

                        <div className="admin-modal-actions">
                            <button type="submit" className="admin-submit-btn" disabled={isSubmitting}>
                                {isEditMode ? 'Αποθήκευση Στοιχείων' : 'Δημιουργία Τάξης'}
                            </button>
                        </div>
                    </form>

                    {isEditMode && details && (
                        <>
                            <div className="admin-form-group">
                                <label>Καθηγητής</label>
                                <select
                                    className="admin-form-input"
                                    value={professorId}
                                    onChange={(e) => handleProfessorChange(e.target.value)}
                                    disabled={isSubmitting}
                                >
                                    <option value="">— Χωρίς καθηγητή —</option>
                                    {availableProfessors.map((p) => (
                                        <option key={p.id} value={p.id}>{p.first_name} {p.last_name} ({p.email})</option>
                                    ))}
                                </select>
                                <span className="admin-class-hint">
                                    Εμφανίζονται οι διαθέσιμοι καθηγητές.
                                </span>
                            </div>

                            <div className="admin-class-section">
                                <h3>Φοιτητές ({details.student_count} / {details.max_students})</h3>
                                {details.students.length === 0 ? (
                                    <p className="admin-class-hint">Η τάξη δεν έχει ακόμα φοιτητές.</p>
                                ) : (
                                    <ul className="admin-class-list">
                                        {details.students.map((s) => (
                                            <li key={s.id}>
                                                <span>
                                                    <strong>{s.first_name} {s.last_name}</strong>
                                                    <span className="admin-class-email">{s.email}</span>
                                                </span>
                                                <button
                                                    type="button"
                                                    className="admin-row-btn admin-delete-btn"
                                                    onClick={() => handleRemoveStudent(s)}
                                                    disabled={isSubmitting}
                                                    title="Αφαίρεση από την τάξη"
                                                >
                                                    &#10005;
                                                </button>
                                            </li>
                                        ))}
                                    </ul>
                                )}
                            </div>

                            <div className="admin-class-section">
                                <h3>Προσθήκη φοιτητών ({freeSeats > 0 ? `${freeSeats} ελεύθερες θέσεις` : 'H τάξη είναι πλήρης'})</h3>
                                {candidateStudents.length === 0 ? (
                                    <p className="admin-class-hint">Δεν υπάρχουν διαθέσιμοι φοιτητές.</p>
                                ) : (
                                    <ul className="admin-class-list selectable">
                                        {candidateStudents.map((s) => (
                                            <li key={s.id} onClick={() => !isSubmitting && toggleStudent(s.id)}>
                                                <span>
                                                    <input
                                                        type="checkbox"
                                                        checked={selectedStudents.includes(s.id)}
                                                        readOnly
                                                    />
                                                    <strong>{s.first_name} {s.last_name}</strong>
                                                    <span className="admin-class-email">{s.email}</span>
                                                </span>
                                                {s.assigned_class_name ? (
                                                    <span className="admin-class-hint">Μετακίνηση από «{s.assigned_class_name}»</span>
                                                ) : (
                                                    <span className="admin-unassigned-badge">Χωρίς τάξη</span>
                                                )}
                                            </li>
                                        ))}
                                    </ul>
                                )}
                                <div className="admin-modal-actions">
                                    <button
                                        type="button"
                                        className="admin-submit-btn"
                                        onClick={handleAddStudents}
                                        disabled={isSubmitting || selectedStudents.length === 0}
                                    >
                                        Προσθήκη επιλεγμένων ({selectedStudents.length})
                                    </button>
                                </div>
                            </div>
                        </>
                    )}
                </div>
            </div>
        </div>
    );
}
