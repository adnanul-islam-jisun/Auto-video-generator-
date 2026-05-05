import os
import glob
import subprocess
import json
from google.api_core.client_options import ClientOptions
from google.cloud.speech_v2 import SpeechClient
from google.cloud.speech_v2.types import cloud_speech
from google.cloud import storage

MAX_AUDIO_LENGTH_SECS = 8 * 60 * 60
BUCKET_NAME = "adnan_data"
GCS_AUDIO_PATH = "audio-files/temp_audio.wav"
GCS_OUTPUT_FOLDER_PREFIX = "transcripts/temp_job/"

def find_audio_file():
    """Finds the first valid audio file in assets/voiceovers/."""
    audio_dir = "assets/voiceovers"
    if not os.path.exists(audio_dir):
        print(f"Directory {audio_dir} does not exist.")
        return None
    
    for f in os.listdir(audio_dir):
        if f.startswith("."):
            continue
        ext = os.path.splitext(f)[1].lower()
        if ext in [".m4a", ".mp3", ".wav", ".aac", ".flac", ".ogg"]:
            return os.path.join(audio_dir, f)
            
    return None

def convert_to_wav(input_path, output_path):
    """Converts audio to LINEAR16, 44.1kHz, stereo WAV using ffmpeg."""
    print(f"Converting {input_path} to {output_path}...")
    cmd = [
        "ffmpeg", "-y", "-i", input_path,
        "-ac", "2", "-ar", "44100", "-c:a", "pcm_s16le",
        output_path
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print("Conversion complete.")

def upload_to_gcs(local_path, bucket_name, gcs_path):
    """Uploads a local file to GCS."""
    print(f"Uploading {local_path} to gs://{bucket_name}/{gcs_path}...")
    storage_client = storage.Client()
    bucket = storage_client.bucket(bucket_name)
    blob = bucket.blob(gcs_path)
    blob.upload_from_filename(local_path)
    print("Upload complete.")

def delete_from_gcs(bucket_name, prefix):
    """Deletes blobs from GCS matching a prefix."""
    storage_client = storage.Client()
    bucket = storage_client.bucket(bucket_name)
    blobs = bucket.list_blobs(prefix=prefix)
    for blob in blobs:
        blob.delete()
        print(f"Deleted gs://{bucket_name}/{blob.name}")

def download_transcript(bucket_name, prefix, output_path):
    """Downloads the transcript JSON from GCS."""
    storage_client = storage.Client()
    bucket = storage_client.bucket(bucket_name)
    blobs = list(bucket.list_blobs(prefix=prefix))
    
    for blob in blobs:
        if blob.name.endswith(".json"):
            print(f"Downloading transcript from gs://{bucket_name}/{blob.name}...")
            blob.download_to_filename(output_path)
            
            # Formatting checks can go here if the JSON structure is slightly nested.
            # BatchRecognize writes BatchRecognizeResults as JSON.
            # The structure matches the previously saved voice_details.json format.
            return True
            
    print("No JSON transcript found in output folder.")
    return False

def run_batch_recognize(audio_gcs_uri, gcs_output_uri):
    """Runs the GCP Speech-to-Text v2 BatchRecognize."""
    print("Starting Speech-to-Text BatchRecognize...")
    client = SpeechClient(
        client_options=ClientOptions(
            api_endpoint="asia-south1-speech.googleapis.com",
        ),
    )

    config = cloud_speech.RecognitionConfig(
        explicit_decoding_config=cloud_speech.ExplicitDecodingConfig(
            encoding="LINEAR16",
            sample_rate_hertz=44100,
            audio_channel_count=2
        ),
        features=cloud_speech.RecognitionFeatures(
            enable_word_time_offsets=True,
        ),
        model="chirp_3",
        language_codes=["bn-BD"],
    )

    output_config = cloud_speech.RecognitionOutputConfig(
        gcs_output_config=cloud_speech.GcsOutputConfig(uri=gcs_output_uri),
    )

    files = [cloud_speech.BatchRecognizeFileMetadata(uri=audio_gcs_uri)]

    request = cloud_speech.BatchRecognizeRequest(
        recognizer="projects/software-469121/locations/asia-south1/recognizers/_",
        config=config,
        files=files,
        recognition_output_config=output_config,
    )
    operation = client.batch_recognize(request=request)

    print("Waiting for operation to complete...")
    response = operation.result(timeout=3 * MAX_AUDIO_LENGTH_SECS)
    print("Batch transcription completed.")

def main():
    audio_path = find_audio_file()
    if not audio_path:
        print("No audio file found in assets/voiceovers/")
        return

    print(f"Found audio file: {audio_path}")
    temp_wav = "output_temp.wav"
    
    try:
        # Step 1: Convert to WAV
        convert_to_wav(audio_path, temp_wav)
        
        # Step 2: Clean up any previous temp GCS files
        delete_from_gcs(BUCKET_NAME, GCS_AUDIO_PATH)
        delete_from_gcs(BUCKET_NAME, GCS_OUTPUT_FOLDER_PREFIX)
        
        # Step 3: Upload to GCS
        upload_to_gcs(temp_wav, BUCKET_NAME, GCS_AUDIO_PATH)
        
        # Step 4: Run transcription
        audio_uri = f"gs://{BUCKET_NAME}/{GCS_AUDIO_PATH}"
        output_uri = f"gs://{BUCKET_NAME}/{GCS_OUTPUT_FOLDER_PREFIX}"
        run_batch_recognize(audio_uri, output_uri)
        
        # Step 5: Download transcript
        success = download_transcript(BUCKET_NAME, GCS_OUTPUT_FOLDER_PREFIX, "voice_details.json")
        if success:
            print("Successfully generated voice_details.json")
        else:
            print("Failed to generate voice_details.json")
            
    finally:
        # Step 6: Cleanup
        if os.path.exists(temp_wav):
            os.remove(temp_wav)
            print("Removed local temporary file.")
        
        # Clean up GCS
        try:
            delete_from_gcs(BUCKET_NAME, GCS_AUDIO_PATH)
            delete_from_gcs(BUCKET_NAME, GCS_OUTPUT_FOLDER_PREFIX)
        except Exception as e:
            print(f"Failed to cleanup GCS: {e}")

if __name__ == "__main__":
    main()
