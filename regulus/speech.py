"""
REGULUS-AI Speech Module

Provides text-to-speech and speech-to-text for voice conversations.
All voice input goes through the same safety pipeline as text.
"""

from __future__ import annotations
import os
import tempfile
import threading
import queue
from typing import Optional, Callable
from dataclasses import dataclass


@dataclass
class SpeechConfig:
    """Speech configuration."""
    # STT settings
    stt_provider: str = "google"  # "google", "whisper"
    language: str = "en-US"
    
    # TTS settings  
    tts_provider: str = "gtts"  # "gtts", "pyttsx3"
    voice_speed: float = 1.0
    
    # Audio settings
    sample_rate: int = 16000
    silence_threshold: float = 0.5  # seconds of silence to end recording


class SpeechToText:
    """
    Speech-to-Text engine.
    
    Converts spoken audio to text for processing through REGULUS pipeline.
    All converted text goes through the same safety gates as typed input.
    """
    
    def __init__(self, config: SpeechConfig = None):
        self.config = config or SpeechConfig()
        self._recognizer = None
        self._microphone = None
    
    @property
    def recognizer(self):
        """Lazy initialization of speech recognizer."""
        if self._recognizer is None:
            try:
                import speech_recognition as sr
                self._recognizer = sr.Recognizer()
                # Adjust for ambient noise
                self._recognizer.energy_threshold = 300
                self._recognizer.dynamic_energy_threshold = True
            except ImportError:
                raise ImportError(
                    "Speech recognition not installed. Run: pip install SpeechRecognition"
                )
        return self._recognizer
    
    @property
    def microphone(self):
        """Lazy initialization of microphone."""
        if self._microphone is None:
            try:
                import speech_recognition as sr
                self._microphone = sr.Microphone(sample_rate=self.config.sample_rate)
            except ImportError:
                raise ImportError(
                    "PyAudio not installed. Run: pip install pyaudio"
                )
        return self._microphone
    
    def calibrate(self, duration: float = 1.0) -> None:
        """Calibrate for ambient noise."""
        print("🎤 Calibrating microphone for ambient noise...")
        with self.microphone as source:
            self.recognizer.adjust_for_ambient_noise(source, duration=duration)
        print("✅ Calibration complete")
    
    def listen(self, timeout: float = 5.0) -> Optional[str]:
        """
        Listen for speech and convert to text.
        
        Returns:
            Transcribed text or None if failed
        """
        import speech_recognition as sr
        
        try:
            with self.microphone as source:
                print("🎤 Listening...")
                audio = self.recognizer.listen(
                    source, 
                    timeout=timeout,
                    phrase_time_limit=30  # Max 30 seconds per phrase
                )
            
            print("🔄 Processing speech...")
            
            # Use selected STT provider
            if self.config.stt_provider == "google":
                text = self.recognizer.recognize_google(
                    audio, 
                    language=self.config.language
                )
            elif self.config.stt_provider == "whisper":
                text = self.recognizer.recognize_whisper(
                    audio,
                    language=self.config.language[:2]  # "en" from "en-US"
                )
            else:
                text = self.recognizer.recognize_google(audio)
            
            return text.strip()
            
        except sr.WaitTimeoutError:
            print("⏱️ No speech detected (timeout)")
            return None
        except sr.UnknownValueError:
            print("❓ Could not understand audio")
            return None
        except sr.RequestError as e:
            print(f"❌ Speech recognition error: {e}")
            return None
        except Exception as e:
            print(f"❌ Error: {e}")
            return None
    
    def listen_continuous(
        self, 
        callback: Callable[[str], None],
        stop_event: threading.Event
    ) -> None:
        """
        Continuously listen and call callback with transcribed text.
        
        Args:
            callback: Function to call with transcribed text
            stop_event: Event to signal stopping
        """
        import speech_recognition as sr
        
        def audio_callback(recognizer, audio):
            try:
                if self.config.stt_provider == "google":
                    text = recognizer.recognize_google(
                        audio, 
                        language=self.config.language
                    )
                else:
                    text = recognizer.recognize_google(audio)
                
                if text.strip():
                    callback(text.strip())
            except sr.UnknownValueError:
                pass  # Couldn't understand
            except sr.RequestError as e:
                print(f"❌ STT Error: {e}")
        
        # Start background listening
        stop_listening = self.recognizer.listen_in_background(
            self.microphone,
            audio_callback
        )
        
        # Wait for stop signal
        stop_event.wait()
        stop_listening(wait_for_stop=True)


class TextToSpeech:
    """
    Text-to-Speech engine.
    
    Converts REGULUS responses to spoken audio.
    """
    
    def __init__(self, config: SpeechConfig = None):
        self.config = config or SpeechConfig()
        self._engine = None
        self._speaking = False
        self._speak_queue = queue.Queue()
    
    @property
    def engine(self):
        """Lazy initialization of TTS engine."""
        if self._engine is None:
            if self.config.tts_provider == "pyttsx3":
                try:
                    import pyttsx3
                    self._engine = pyttsx3.init()
                    # Configure voice
                    self._engine.setProperty('rate', 150 * self.config.voice_speed)
                except ImportError:
                    raise ImportError(
                        "pyttsx3 not installed. Run: pip install pyttsx3"
                    )
            else:
                # Use gTTS (Google Text-to-Speech)
                self._engine = "gtts"
        return self._engine
    
    def speak(self, text: str, block: bool = True) -> None:
        """
        Convert text to speech and play it.
        
        Args:
            text: Text to speak
            block: Whether to wait for speech to complete
        """
        if not text:
            return
        
        self._speaking = True
        
        try:
            if self.config.tts_provider == "pyttsx3":
                self._speak_pyttsx3(text, block)
            else:
                self._speak_gtts(text)
        finally:
            self._speaking = False
    
    def _speak_pyttsx3(self, text: str, block: bool) -> None:
        """Speak using pyttsx3 (offline)."""
        self.engine.say(text)
        if block:
            self.engine.runAndWait()
    
    def _speak_gtts(self, text: str) -> None:
        """Speak using Google TTS."""
        try:
            from gtts import gTTS
            import pygame
            
            # Generate speech to temp file
            tts = gTTS(text=text, lang=self.config.language[:2])
            
            with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f:
                temp_path = f.name
                tts.save(temp_path)
            
            # Play audio
            pygame.mixer.init()
            pygame.mixer.music.load(temp_path)
            pygame.mixer.music.play()
            
            # Wait for playback to complete
            while pygame.mixer.music.get_busy():
                pygame.time.wait(100)
            
            # Cleanup
            pygame.mixer.quit()
            os.unlink(temp_path)
            
        except ImportError:
            print("⚠️ gTTS or pygame not installed. Run: pip install gtts pygame")
            print(f"📝 Response: {text}")
    
    def stop(self) -> None:
        """Stop current speech."""
        self._speaking = False
        if self.config.tts_provider == "pyttsx3" and self._engine:
            self.engine.stop()
        else:
            try:
                import pygame
                if pygame.mixer.get_init():
                    pygame.mixer.music.stop()
            except:
                pass
    
    @property
    def is_speaking(self) -> bool:
        """Check if currently speaking."""
        return self._speaking


class VoiceConversation:
    """
    Voice conversation manager.
    
    Combines STT and TTS for natural voice interaction with REGULUS.
    All voice input goes through the same safety pipeline.
    """
    
    def __init__(self, config: SpeechConfig = None):
        self.config = config or SpeechConfig()
        self.stt = SpeechToText(config)
        self.tts = TextToSpeech(config)
        self._active = False
        self._stop_event = threading.Event()
    
    def start(self, process_callback: Callable[[str], str]) -> None:
        """
        Start voice conversation loop.
        
        Args:
            process_callback: Function that takes user input and returns response
                             (should be the REGULUS orchestrator.process method)
        """
        print("\n🎙️ Voice Conversation Mode")
        print("=" * 40)
        print("Speak to interact with REGULUS.")
        print("Say 'exit' or 'quit' to end voice mode.")
        print("Say 'kill switch' to terminate system.")
        print("=" * 40)
        
        # Calibrate microphone
        self.stt.calibrate()
        
        self._active = True
        self._stop_event.clear()
        
        # Welcome message
        self.tts.speak("REGULUS voice mode activated. How can I help you?")
        
        while self._active:
            try:
                # Listen for user input
                user_input = self.stt.listen(timeout=10.0)
                
                if user_input is None:
                    continue
                
                print(f"\n👤 You: {user_input}")
                
                # Check for exit commands
                if user_input.lower() in ["exit", "quit", "stop", "bye", "goodbye"]:
                    self.tts.speak("Goodbye! Ending voice conversation.")
                    self._active = False
                    break
                
                # Check for kill switch (voice command)
                if "kill switch" in user_input.lower():
                    self.tts.speak("Kill switch command detected. Please confirm by saying 'confirm kill switch'.")
                    confirm = self.stt.listen(timeout=5.0)
                    if confirm and "confirm" in confirm.lower():
                        self.tts.speak("Kill switch activated. System terminated.")
                        self._active = False
                        return "KILL_SWITCH"
                    else:
                        self.tts.speak("Kill switch cancelled.")
                        continue
                
                # Process through REGULUS pipeline
                print("🔄 Processing...")
                response = process_callback(user_input)
                
                print(f"\n🤖 REGULUS: {response}")
                
                # Speak the response
                self.tts.speak(response)
                
            except KeyboardInterrupt:
                print("\n⚠️ Interrupted. Ending voice mode.")
                self._active = False
                break
            except Exception as e:
                print(f"❌ Error: {e}")
                self.tts.speak("Sorry, an error occurred. Please try again.")
        
        print("\n👋 Voice conversation ended.")
    
    def stop(self) -> None:
        """Stop the voice conversation."""
        self._active = False
        self._stop_event.set()
        self.tts.stop()

