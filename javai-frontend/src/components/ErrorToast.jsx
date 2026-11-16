import './ErrorToast.css';
import { useEffect } from 'react';

export function ErrorToast({ message, onClose, duration = 5000 }) {
    useEffect(() => {
        if (!message) return;
        const timer = setTimeout(onClose, duration);
        return () => clearTimeout(timer);
    }, [message, onClose, duration]);

    if (!message) return null;

    return (
        <div className="error-toast" role="alert" style={{ '--toast-duration': `${duration}ms` }}>
            <span className="error-toast-icon">&#9888;</span>
            <span className="error-toast-message">{message}</span>
            <button className="error-toast-close" onClick={onClose} aria-label="Κλείσιμο">
                &times;
            </button>
        </div>
    );
}
