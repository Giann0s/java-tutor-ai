import logging
from datetime import datetime

from sqlalchemy.orm import Session

from app.models.chat import Conversation, Message
from app.models.user import User
from app.services import llm_service, topic_service


def process_chat_message(db: Session, user_id: int, conversation_id: int, user_text: str, is_professor: bool = False):
    if conversation_id == 0:
        dynamic_title = user_text[:35] + "..." if len(user_text) > 35 else user_text

        conversation = Conversation(
            title=dynamic_title,
            user_id=user_id,
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        db.add(conversation)
        db.commit()
        db.refresh(conversation)
    else:
        conversation = db.query(Conversation).filter(
            Conversation.id == conversation_id,
            Conversation.user_id == user_id
        ).first()

        if not conversation:
            return None

    previous_messages = db.query(Message).filter(
        Message.conversation_id == conversation.id
    ).order_by(Message.created_at.asc()).all()

    user_message = Message(
        conversation_id=conversation.id,
        sender_role="user",
        content=user_text,
        created_at=datetime.now()
    )

    db.add(user_message)
    db.commit()

    try:
        if is_professor:
            ai_output = llm_service.llm_chat_professor(
                new_message=user_text,
                db_messages=previous_messages
            )
        else:
            # Παίρνουμε τα topics της ύλης του φοιτητή ώστε να γνωρίζει πως να κάνει
            # τις αντιστοιχίσεις το LLM.
            student = db.query(User).filter(User.id == user_id).first()
            user_topics = topic_service.get_topics_for_user(db, student)
            allowed_topic_ids = {t["id"] for t in user_topics}
            topics_string = topic_service.topics_to_prompt(user_topics)

            ai_output = llm_service.llm_chat(
                new_message=user_text,
                db_messages=previous_messages,
                dynamic_topics=topics_string
            )

            # Το mastery ενημερώνεται μόνο για topics της ύλης του φοιτητή
            if ai_output.topic_id is not None and ai_output.topic_id not in allowed_topic_ids:
                ai_output.topic_id = None
    except Exception as e:
        logging.error(f"LLM Error: {str(e)}")
        # Αφαιρούμε το μήνυμα του χρήστη (και τη νέα συζήτηση αν δημιουργήθηκε τώρα)
        # για να μην μείνει απλά ένα μήνυμα χωρίς απάντηση
        db.delete(user_message)
        if conversation_id == 0:
            db.delete(conversation)
        db.commit()
        return False

    ai_message = Message(
        conversation_id=conversation.id,
        sender_role="model",
        content=ai_output.reply,
        created_at=datetime.now()
    )
    db.add(ai_message)
    conversation.updated_at = ai_message.created_at
    db.commit()
    db.refresh(ai_message)

    return {
        "conversation_id": conversation.id,
        "title": conversation.title,
        "ai_response": ai_output.reply,
        "topic_id": ai_output.topic_id,
        "severity": ai_output.severity,
        "ai_message_id": ai_message.id
    }


def get_conversations(db: Session, user_id: int):
    return db.query(Conversation).filter(Conversation.user_id == user_id).order_by(Conversation.updated_at.desc()).all()


def delete_conversation(db: Session, user_id: int, conversation_id: int):
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.user_id == user_id
    ).first()

    if not conversation:
        return False

    db.delete(conversation)
    db.commit()
    return True


def get_messages_per_conversation(db: Session, conversation_id: int, user_id: int):
    messages = db.query(Message).join(Conversation).filter(Message.conversation_id == conversation_id,
                                                           Conversation.user_id == user_id).order_by(Message.created_at.asc()).all()

    return messages
