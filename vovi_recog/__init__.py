"""Isolated sign recognition (ASL Citizen): sign video -> English gloss.

extract.py  keypoints of every video of the chosen glosses (on the Mac, MediaPipe = the
            same tracker the HUD uses live, so train and run-time features match)
pack        one compact .npz per vocabulary tier, uploaded to Google Drive for GPU training
"""
