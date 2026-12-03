#include "GemCausticPoseSet.h"
FGemCausticLookup UGemCausticPoseSet::Lookup(FRotator R,float H) const {
 FGemCausticLookup L;
 if(PitchCount<2||YawCount<1||PitchStep<=0||Height1MM<=Height0MM||H<Height0MM-.001f||H>Height1MM+.001f||FMath::Abs(FRotator::NormalizeAxis(R.Roll))>MaxRoll)return L;
 const float P=FRotator::NormalizeAxis(R.Pitch),MaxPitch=MinPitch+PitchStep*(PitchCount-1);
 if(P<MinPitch-.001f||P>MaxPitch+.001f)return L;
 const float Y=FMath::Fmod(FMath::Fmod(R.Yaw,360.f)+360.f,360.f)/(360.f/YawCount),T=FMath::Clamp((P-MinPitch)/PitchStep,0.f,float(PitchCount-1));
 L.YawBase=FMath::FloorToInt(Y)%YawCount;L.YawAlpha=Y-FMath::FloorToInt(Y);
 L.PitchBase=FMath::Min(FMath::FloorToInt(T),PitchCount-2);L.PitchAlpha=T-L.PitchBase;L.HeightAlpha=FMath::Clamp((H-Height0MM)/(Height1MM-Height0MM),0.f,1.f);L.Valid=true;return L;
}
