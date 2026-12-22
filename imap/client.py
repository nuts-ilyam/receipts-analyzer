from typing import List

from imap_tools import MailBox, AND, MailMessage

from core.logging import time_logging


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

    @time_logging()
    def get_unread_messages(self) -> list[MailMessage]:
        """Retrieve unread messages from the configured mailbox folder.

        Returns:
            A list of unread email messages.

        Notes:
            Retrieved messages are not marked as read.
        """

        with MailBox(self.host).login(
                    self.username,
                    self.password,
                    initial_folder=self.folder) as mailbox:
            messages = mailbox.fetch(
                AND(seen=False),
                mark_seen=False,
            )

            return list(messages)

    def get_messages_from(self, sender: str) -> List[MailMessage]:
        """Retrieve unread messages matching the specified sender.

        Args:
            sender: Sender address or IMAP FROM search value.

        Returns:
            A list of matching unread email messages.
        """
        with MailBox(self.host).login(
                self.username,
                self.password,
                initial_folder=self.folder,
        ) as mailbox:
            messages = mailbox.fetch(
                AND(
                    seen=False,
                    from_=sender,
                ),
                mark_seen=False,
            )

            return list(messages)