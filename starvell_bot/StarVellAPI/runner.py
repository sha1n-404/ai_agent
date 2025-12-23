import logging
import time


class Runner:
    def __init__(self, account, poll_interval: float = 5.0, config=None):
        self.account = account
        self.poll_interval = poll_interval
        self.config = config or {}
        self.logger = logging.getLogger('StarVellBot.cardinal')

    def start(self):
        """Основной цикл: опрашивает Account.get_new_messages() и логирует новые сообщения."""
        self.logger.info("StarVell Runner запущен. Мониторинг событий...")

        try:
            while True:
                try:
                    new_messages = self.account.get_new_messages()
                    if new_messages:
                        for msg in new_messages:
                            chat_id = msg.get('chatId')
                            author = msg.get('author')
                            content = msg.get('content')
                            self.logger.info(f"Новое сообщение | chat:{chat_id} | {author}: {content}")
                    else:
                        self.logger.debug("Новых сообщений нет.")

                except Exception as inner_e:
                    self.logger.error(f"Ошибка при проверке сообщений: {inner_e}", exc_info=True)

                time.sleep(self.poll_interval)

        except KeyboardInterrupt:
            self.logger.info("Runner остановлен вручную (Ctrl+C).")
        except Exception as e:
            self.logger.critical(f"Ошибка в основном цикле Runner: {e}", exc_info=True)
        finally:
            self.logger.info("Runner завершил работу.")