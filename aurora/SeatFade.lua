-- BEGIN STANDALONE SEAT
-- Share the driver's existing dither request. Never change the lens or input.
local seatSolid
local function makeSeatGate()
    local owner,body,map,system,manager,target,first,last,active
    return function(w,pc,actor,cam,retain)
        local mgr,view=field(pc,"PlayerCameraManager"),call(pc,"GetViewTarget")
        local same=owner==pc and body==actor and map==w and system==cam and manager==mgr and target==view
            and last and elapsed-last<=.35
        local held=same and active
        active,last=false,nil
        local interactive=field(field(UE,"EWorldState"),"EWS_Interactive")
        if not interactive or call(field(_SP,"WorldStateSystem"),"GetCurrentWorldState")~=interactive
            or not valid(pc) or call(pc,"IsLocalController")~=true or not valid(actor)
            or call(actor,"GetWorld")~=w or not valid(mgr) or not valid(view)
            or (view~=actor and className(view)~="SPCameraManagerProxyActor")
            or field(pc,"bCinematicMode") or field(cam,"bDialogueCameraActive")
            or call(cam,"IsObserveCameraActive")~=false
            or (field(actor,"IsAiming") and call(actor,"IsAiming")~=false)
            or (retain and not held) or (field(pc,"bShowMouseCursor")==true)~=retain then return false end
        local sit=field(field(UE,"ECharacterInteractionState"),"SitChair")
        local getter=field(actor,"GetCharacterInteractionState")
        local value=getter and getter(actor) or field(actor,"CharacterInteractionState")
            or call(actor,"GetCharacterInteractionState_CPP") or call(pc,"GetPlayerInteractionState")
        local roles=field(_SP,"RoleManagerSystem")
        value=value or call(roles,"GetCharacterInteractionState") or call(roles,"GetCharacterInteractionState_CPP")
            or call(roles,"GetPlayerInteractionState")
        local posture=field(field(actor,"PostureComp"),"NameOfCurrentPosture")
        local name=type(posture)=="string" and posture or call(posture,"ToString")
        local chair=(sit~=nil and sit==value) or name=="ChairLoop" or name=="ChairLoopPerform"
        if not chair then
            -- Some seats expose only Interactive. Require a stationary local
            -- character and a steep angle, with hysteresis near the threshold.
            if not sit or value~=nil or posture~=nil then return false end
            local v=call(actor,"GetVelocity")
            if not v or not (v.X*v.X+v.Y*v.Y+v.Z*v.Z<=4) then return false end
        end
        if not same then
            owner,body,map,system,manager,target,first=pc,actor,w,cam,mgr,view,elapsed
        end
        last=elapsed
        local pitch=field(call(mgr,"GetCameraRotation"),"Pitch")
        active=chair or (elapsed-first>=.35 and type(pitch)=="number"
            and pitch>=(held and 30 or 40) and pitch<=90.1)
        return active
    end
end
local seatGate=makeSeatGate()
-- END STANDALONE SEAT
