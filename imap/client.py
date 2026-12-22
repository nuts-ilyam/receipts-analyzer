from imap_tools import MailBox, AND, MailMessage

from core.logging import time_logging

IMAP_TIMEOUT = 30

class EmailClient:
    def __init__(self,
                 host: str,
                 username: str,
                 password: str,
                 folder: str = "INBOX"):
        self.host = host
        self.username = username
        self.password = password
        self.folder = folder

    def _fetch_messages(self, criteria) -> list[MailMessage]:
        """Fetch messages matching the supplied IMAP search criteria.

        Args:
            criteria: IMAP search criteria used to filter messages.

        Returns:
            A list of matching email messages.

        Notes:
            Messages retain their original read status.
            The mailbox connection is closed after retrieval.
        """
        with MailBox(self.host, timeout=IMAP_TIMEOUT).login(
                self.username,
                self.password,
                initial_folder=self.folder,
        ) as mailbox:
            return list(
                mailbox.fetch(criteria, mark_seen=False)
            )

    @time_logging()
    def get_unread_messages(self) -> list[MailMessage]:
        return self._fetch_messages(AND(seen=False))

    @time_logging()
    def get_unread_messages_from(self, sender: str) -> list[MailMessage]:
        return self._fetch_messages(
            AND(seen=False, from_=sender)
        )