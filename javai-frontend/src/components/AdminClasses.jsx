import { useEffect, useState, useCallback } from 'react';
import api from '../api/axiosConfig';
import { AdminClassModal } from './AdminClassModal';

export function AdminClasses({ users, onUsersChanged }) {
    const [classes, setClasses] = useState([]);
    const [isLoading, setIsLoading] = useState(true);
    const [error, setError] = useState('');
    const [isModalOpen, setIsModalOpen] = useState(false);
    const [editingClassId, setEditingClassId] = useState(null);

    const fetchClasses = useCallback(async () => {
        try {
            const response = await api.get('/classes/');
            setClasses(response.data);
            setError('');
        } catch (err) {
            console.error("Σφάλμα φόρτωσης τάξεων:", err);
            setError("Αδυναμία φόρτωσης της λίστας τάξεων.");
        } finally {
            setIsLoading(false);
        }
    }, []);

    useEffect(() => {
        const loadInitialClasses = async () => {
            try {
                const response = await api.get('/classes/');
                setClasses(response.data);
            } catch (err) {
                console.error("Σφάλμα φόρτωσης τάξεων:", err);
                setError("Αδυναμία φόρτωσης της λίστας τάξεων.");
            } finally {
                setIsLoading(false);
            }
        };

        loadInitialClasses();
    }, []);

    const handleOpenCreate = () => {
        setEditingClassId(null);
        setIsModalOpen(true);
    };

    const handleOpenEdit = (classId) => {
        setEditingClassId(classId);
        setIsModalOpen(true);
    };

    const handleChanged = async () => {
        await fetchClasses();
        onUsersChanged();
    };

    const handleDelete = async (cls) => {
        if (!window.confirm(`Διαγραφή της τάξης «${cls.name}»; Οι φοιτητές της θα επιστρέψουν σε λειτουργία εξάσκησης.`)) {
            return;
        }
        try {
            await api.delete(`/classes/${cls.id}`);
            await handleChanged();
        } catch (err) {
            alert(err.response?.data?.detail || "Σφάλμα κατά τη διαγραφή της τάξης.");
        }
    };

    return (
        <>
            <div className="admin-toolbar">
                <span className="admin-stat-label">{classes.length} τάξεις</span>
                <button className="admin-new-user-btn" onClick={handleOpenCreate}>
                    + Νέα Τάξη
                </button>
            </div>

            <div className="admin-table-card">
                {isLoading ? (
                    <div className="admin-status-msg">Φόρτωση τάξεων...</div>
                ) : error ? (
                    <div className="admin-error-msg">{error}</div>
                ) : classes.length === 0 ? (
                    <div className="admin-status-msg">Δεν υπάρχουν τάξεις. Δημιουργήστε την πρώτη!</div>
                ) : (
                    <table className="admin-users-table">
                        <thead>
                            <tr>
                                <th>ID</th>
                                <th>Τάξη</th>
                                <th>Καθηγητής</th>
                                <th>Φοιτητές</th>
                                <th className="admin-actions-col">Ενέργειες</th>
                            </tr>
                        </thead>
                        <tbody>
                            {classes.map((c) => (
                                <tr key={c.id}>
                                    <td className="admin-id-cell">#{c.id}</td>
                                    <td className="admin-name-cell">{c.name}</td>
                                    <td>
                                        {c.professor
                                            ? `${c.professor.first_name} ${c.professor.last_name}`
                                            : <span className="admin-unassigned-badge">Χωρίς καθηγητή</span>}
                                    </td>
                                    <td>
                                        <span className={c.student_count >= c.max_students ? 'admin-text-amber' : ''}>
                                            {c.student_count} / {c.max_students}
                                        </span>
                                    </td>
                                    <td className="admin-actions-cell">
                                        <button
                                            type="button"
                                            className="admin-row-btn admin-edit-btn"
                                            onClick={() => handleOpenEdit(c.id)}
                                            title="Διαχείριση"
                                        >
                                            ✎
                                        </button>
                                        <button
                                            type="button"
                                            className="admin-row-btn admin-delete-btn"
                                            onClick={() => handleDelete(c)}
                                            title="Διαγραφή"
                                        >
                                            &#10005;
                                        </button>
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                )}
            </div>

            <AdminClassModal
                isOpen={isModalOpen}
                onClose={() => setIsModalOpen(false)}
                classId={editingClassId}
                setClassId={setEditingClassId}
                users={users}
                onChanged={handleChanged}
            />
        </>
    );
}
