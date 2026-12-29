import org.nuxel.penguru.VoiceActivityDetector;
import android.os.SystemClock;
import org.nuxel.penguru.VoiceCommandRouter;
public class RouterTest {
  public static void main(String[] args) {
    assert VoiceCommandRouter.sanitizeTranscript("[MUSIC PLAYING] (silence)").isEmpty();
    assert !VoiceCommandRouter.hasWake("pengurus");
    assert VoiceCommandRouter.isStop("Penguru stop");
    assert VoiceCommandRouter.isSend("Penguru send");
    String rest = VoiceCommandRouter.wakeRemainder("Pen Guru code sort in Python");
    assert VoiceCommandRouter.parseMode(rest).mode.equals("codebird");
    assert VoiceCommandRouter.parseMode(rest).rest.equals("sort in Python");
    VoiceActivityDetector vad = new VoiceActivityDetector(700,10000);
    assert !vad.update(-48);
    assert !vad.update(-23);
    SystemClock.now += 90;
    assert !vad.update(-22);
    SystemClock.now += 550;
    assert !vad.update(-50);
    SystemClock.now += 200;
    assert vad.update(-51);
    assert !vad.update(-51);
    System.out.println("Java wake commands, non-speech filter and adaptive endpoint PASS");
  }
}
